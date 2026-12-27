"""Fit novelty's two cutoffs on the Cornell development labels (plan Section 5.2, "Thresholds"; task list,
"Commit novelty").

The rule in the plan: choose the encoder on the Cornell development labels by AUROC, then set the two
cutoffs (t_x on excess similarity, t_3 on the content-trigram share) jointly to maximize balanced accuracy
on the hand-labelled news follow-ups (the 'boundary' stratum), subject to rejecting at least 90% of the
Qwen2.5 3B record paraphrases as repetitions. Decision of Dec 24: MPNet, read on the follow-ups, and the
same-quantity number rule (novelty.changed_quantity).

Inputs (all under data/derived/09_collapse_wild/): novelty/features_{dev,paraphrases,first_reports}_<enc>.parquet
from novelty_cornell.py, labels/novelty_dev_key.parquet and labels/novelty_dev_labels.csv (newest row per
item counts; 'unusable' items are left out of the fit).

Outputs, with keys and numbers only, no text:
    novelty/config_cornell.json        the encoder, cutoffs, number rule, the label file's SHA-256 and the fit
    novelty/fit_report_cornell.json    AUROC with 90% bootstrap intervals, and errors on follow-ups, all
                                       development items, paraphrases and first reports, by route

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/novelty_fit.py --encoder mpnet --number-rule same_quantity
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.collapse_wild import entity_novelty as NV  # noqa: E402
from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402

FIT_STRATUM = 'boundary'
MIN_PARAPHRASE_REJECTION = 0.90
TX_GRID = np.round(np.arange(-0.10, 0.60 + 1e-9, 0.005), 3)
T3_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 1.01]
BOOT, SEED = 2000, 20261224


def dev_table(encoder):
    labels_path = DERIVED / 'labels' / 'novelty_dev_labels.csv'
    lab = pd.read_csv(labels_path).groupby('id').last()['label']
    key = pd.read_parquet(DERIVED / 'labels' / 'novelty_dev_key.parquet')[['id', 'row', 'j', 'stratum']]
    f = pd.read_parquet(DERIVED / 'novelty' / f'features_dev_{encoder}.parquet')
    d = f.merge(key, on=['row', 'j']).set_index('id').join(lab)
    assert len(d) == len(key) and d.label.notna().all(), 'every development item needs a label'
    return d, hashlib.sha256(labels_path.read_bytes()).hexdigest()


def routes(df, tx, t3, rule):
    return pd.Series([NV.decide(r, tx, t3, number_rule=rule) for r in df.to_dict('records')], index=df.index)


def scores(y_new, pred_new):
    y, p = np.asarray(y_new, bool), np.asarray(pred_new, bool)
    tpr = p[y].mean() if y.any() else np.nan
    tnr = (~p[~y]).mean() if (~y).any() else np.nan
    return dict(n=int(len(y)), new=int(y.sum()), stated=int((~y).sum()), recall=round(float(tpr), 3),
                specificity=round(float(tnr), 3), balanced_accuracy=round(float((tpr + tnr) / 2), 3),
                precision=round(float(y[p].mean()), 3) if p.any() else None, flagged=int(p.sum()))


def auroc(y, s, rng):
    y, s = np.asarray(y, int), np.asarray(s, float)
    bs = []
    for _ in range(BOOT):
        i = rng.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(i):
            bs.append(roc_auc_score(y[i], s[i]))
    return dict(auroc=round(float(roc_auc_score(y, s)), 3), lo90=round(float(np.percentile(bs, 5)), 3),
                hi90=round(float(np.percentile(bs, 95)), 3), n=int(len(y)), stated=int((1 - y).sum()))


def fit(fol, para, rule):
    y = (fol.label == 'new').values
    best = None
    for tx in TX_GRID:
        for t3 in T3_GRID:
            rej = float(routes(para, tx, t3, rule).isna().mean())
            if rej < MIN_PARAPHRASE_REJECTION:
                continue
            ba = scores(y, routes(fol, tx, t3, rule).notna().values)['balanced_accuracy']
            # ties: higher paraphrase rejection, then the stricter (lower) t_x, then the lower t_3
            cand = (ba, rej, -tx, -t3)
            if best is None or cand > best[0]:
                best = (cand, float(tx), float(t3))
    if best is None:
        raise SystemExit('no cutoff pair rejects 90% of paraphrases')
    return best[1], best[2]


def main(encoder, rule):
    rng = np.random.default_rng(SEED)
    d, sha = dev_table(encoder)
    para = pd.read_parquet(DERIVED / 'novelty' / f'features_paraphrases_{encoder}.parquet')
    first = pd.read_parquet(DERIVED / 'novelty' / f'features_first_reports_{encoder}.parquet')
    if rule == 'same_quantity':
        for name, t in (('dev', d), ('paraphrases', para), ('first_reports', first)):
            assert 'changed_quantity' in t, f'rerun novelty_cornell.py {name} --encoder {encoder}'
    usable = d[d.label != 'unusable']
    fol = usable[usable.stratum == FIT_STRATUM]
    tx, t3 = fit(fol, para, rule)

    report = dict(encoder=encoder, number_rule=rule, t_excess=tx, t_trigram=t3, auroc={}, errors={})
    for name, t in (('all_usable', usable), ('follow_ups', fol),
                    ('general_news', usable[usable.stratum == 'general_news']),
                    ('general_opinion', usable[usable.stratum == 'general_opinion'])):
        y = (t.label == 'new').values
        report['auroc'][name] = auroc(y, -t.excess.values, rng)
        r = routes(t, tx, t3, rule)
        e = scores(y, r.notna().values)
        e['routes_on_stated'] = r[~y].value_counts().to_dict()
        e['routes_on_new'] = r[y].value_counts().to_dict()
        report['errors'][name] = e
    for name, t in (('paraphrases', para), ('first_reports', first)):
        r = routes(t, tx, t3, rule)
        report['errors'][name] = dict(n=int(len(t)), flagged_new=round(float(r.notna().mean()), 3),
                                      routes=r.value_counts().to_dict())
    report['label_counts'] = d.label.value_counts().to_dict()

    config = dict(campus='cornell', encoder=encoder, encoder_model=NV.ENCODERS[encoder], t_excess=tx,
                  t_trigram=t3, number_rule=rule, fit_stratum=FIT_STRATUM,
                  min_paraphrase_rejection=MIN_PARAPHRASE_REJECTION, labels_sha256=sha,
                  fit=report['errors']['follow_ups'], paraphrase_rejection=round(
                      1 - report['errors']['paraphrases']['flagged_new'], 3))
    out = DERIVED / 'novelty'
    (out / 'config_cornell.json').write_text(json.dumps(config, indent=1))
    (out / 'fit_report_cornell.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(config, indent=1))
    print(json.dumps(report['auroc'], indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--encoder', choices=sorted(NV.ENCODERS), default='mpnet')
    ap.add_argument('--number-rule', choices=['any', 'same_quantity'], default='same_quantity')
    a = ap.parse_args()
    main(a.encoder, a.number_rule)
