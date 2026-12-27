"""Apply the verifier adoption rule (task list, "Plan for a main-track paper", written Dec 24 before the
verifier was run) to the Cornell development labels.

Scores compared, each oriented so that higher means more likely new:
    mpnet_excess     minus the excess similarity (the committed MPNet scorer's continuous score)
    verifier         1 minus the highest entailment probability over the 5 closest same-entity sentences
    combined         the mean of the two scores' ranks (a simple cascade-free combination)

The rule keeps MPNet unless a verifier score meets all four conditions:
    1. AUROC on all usable development items at least 0.05 above mpnet_excess
    2. higher specificity on opinion items, each score cut at the highest threshold that keeps recall on all
       usable items at or above 0.70
    3. at least 90% of the Qwen2.5 3B paraphrases scored below that same threshold (rejected as repetitions)
    4. an estimated field cost of at most about 2 GPU hours for 139,000 pre-2022 held-out statements

Inputs: novelty/verifier_{dev,dev_opinion2,paraphrases}_mpnet_deberta.parquet (verifier_cornell.py) and the
label files labels/novelty_dev_labels.csv and, if it exists, labels/novelty_dev_opinion2_labels.csv (newest
row per item; unusable items left out). Output: novelty/verifier_eval_cornell.json (numbers only).

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/verifier_eval.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402

TAG = 'mpnet_deberta'
FIELD_STATEMENTS = 139_000
MIN_GAIN, MIN_RECALL, MIN_REJECT, MAX_GPU_HOURS = 0.05, 0.70, 0.90, 2.0
BOOT, SEED = 2000, 20261224
# Measured Dec 24 on the Apple GPU (DeBERTa NLI, batch 32): the verifier's added cost, 5 pairs per statement.
NLI_PAIRS_PER_SECOND, PAIRS_PER_STATEMENT = 131, 5


def labelled():
    parts = []
    for name, key_set in (('dev', 'novelty_dev'), ('dev_opinion2', 'novelty_dev_opinion2')):
        lab_path = DERIVED / 'labels' / f'{key_set}_labels.csv'
        feat_path = DERIVED / 'novelty' / f'verifier_{name}_{TAG}.parquet'
        if not lab_path.exists() or not feat_path.exists():
            continue
        lab = pd.read_csv(lab_path).groupby('id').last()['label']
        strat = pd.read_parquet(DERIVED / 'labels' / f'{key_set}_key.parquet').set_index('id')['stratum']
        f = pd.read_parquet(feat_path).set_index('key').join(lab).join(strat)
        parts.append(f[f.label.notna()].assign(set=name))
    d = pd.concat(parts)
    return d[d.label != 'unusable'].copy()


def add_scores(d, ref=None):
    d['mpnet_excess'] = -d.excess
    d['verifier'] = d.verifier_novelty
    base = d if ref is None else ref
    # ranks against the labelled items, so paraphrases are placed on the same scale
    for c in ('mpnet_excess', 'verifier'):
        d[c + '_rank'] = np.searchsorted(np.sort(base[c].values), d[c].values, side='right') / len(base)
    d['combined'] = (d.mpnet_excess_rank + d.verifier_rank) / 2
    return d


def threshold_for_recall(score, y, min_recall):
    """The highest threshold t such that 'score >= t' still flags at least min_recall of the new items."""
    s_new = np.sort(score[y == 1])[::-1]
    k = int(np.ceil(min_recall * len(s_new))) - 1
    return float(s_new[k])


def boot_auroc(y, s, rng):
    bs = [roc_auc_score(y[i], s[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(BOOT))
          if 0 < y[i].sum() < len(i)]
    return [round(float(np.percentile(bs, 5)), 3), round(float(np.percentile(bs, 95)), 3)]


def main():
    rng = np.random.default_rng(SEED)
    d = add_scores(labelled())
    para = add_scores(pd.read_parquet(DERIVED / 'novelty' / f'verifier_paraphrases_{TAG}.parquet'), ref=d)
    y = (d.label == 'new').values.astype(int)
    opin = (d.stratum == 'general_opinion').values
    gpu_hours = PAIRS_PER_STATEMENT * FIELD_STATEMENTS / NLI_PAIRS_PER_SECOND / 3600
    out = dict(n=int(len(d)), new=int(y.sum()), stated=int((1 - y).sum()), opinion_n=int(opin.sum()),
               opinion_stated=int(((1 - y) * opin).sum()), sets=sorted(d.set.unique()),
               field_gpu_hours_added=round(gpu_hours, 2), scores={})
    for c in ('mpnet_excess', 'verifier', 'combined'):
        s = d[c].values
        t = threshold_for_recall(s, y, MIN_RECALL)
        flag = s >= t
        out['scores'][c] = dict(
            auroc=round(float(roc_auc_score(y, s)), 3), auroc_90=boot_auroc(y, s, rng),
            auroc_opinion=round(float(roc_auc_score(y[opin], s[opin])), 3) if 0 < y[opin].sum() < opin.sum() else None,
            threshold=round(t, 4), recall=round(float(flag[y == 1].mean()), 3),
            specificity=round(float((~flag[y == 0]).mean()), 3),
            specificity_opinion=round(float((~flag[(y == 0) & opin]).mean()), 3),
            paraphrase_rejection=round(float((para[c].values < t).mean()), 3))
    m = out['scores']['mpnet_excess']
    verdicts = {}
    for c in ('verifier', 'combined'):
        v = out['scores'][c]
        conds = dict(auroc_gain=v['auroc'] - m['auroc'] >= MIN_GAIN,
                     opinion_specificity=v['specificity_opinion'] > m['specificity_opinion'],
                     paraphrases=v['paraphrase_rejection'] >= MIN_REJECT,
                     field_cost=gpu_hours <= MAX_GPU_HOURS)
        verdicts[c] = dict(conditions=conds, adopt=all(conds.values()))
    out['verdicts'] = verdicts
    (DERIVED / 'novelty' / 'verifier_eval_cornell.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
