"""Entailment verifier for novelty, tested on Cornell development items (task list, "Verifier adoption rule").

For each statement, take its same-entity earlier record exactly as novelty uses it (24 months, same paper, the
statement's own article left out), find the k record sentences closest to it by the novelty encoder (names
masked, as in the scorer), and ask a local natural-language-inference model whether any of them entails the
statement (record sentence as premise, statement as hypothesis, both unmasked). The verifier score is the
highest entailment probability; the novelty score derived from it is 1 minus that. The same pass also
recomputes novelty's own features, so the two can be compared item by item.

Sets: dev (labels/novelty_dev_key.parquet), dev_opinion2 (labels/novelty_dev_opinion2_key.parquet) and
paraphrases (novelty/paraphrases_cornell.jsonl, as in novelty_cornell.py). Output, keys and numbers only, no
text: novelty/verifier_<set>_<encoder>_<nli>.parquet and a _meta.json beside it with the timing per statement,
used to estimate the field cost.

Usage, from the repository root (the external model drive must be mounted):
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/verifier_cornell.py dev dev_opinion2 paraphrases
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts/09_collapse_wild'))

import novelty_cornell as NC  # noqa: E402
from src.collapse_wild import entity_novelty as NV  # noqa: E402
from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402
from src.collapse_wild.study_settings import HELD_OUT  # noqa: E402

NLI_MODELS = {'deberta': 'cross-encoder/nli-deberta-v3-base'}
K = 5
OUT = DERIVED / 'novelty'


class NLI:
    """A pretrained NLI cross-encoder, used as it is; returns the entailment probability for each pair."""

    def __init__(self, key, device):
        if os.path.exists('/Volumes/TheodoreMui/hf_cache'):
            os.environ['HF_HOME'] = '/Volumes/TheodoreMui/hf_cache'
        os.environ['HF_HUB_OFFLINE'] = '1'
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(NLI_MODELS[key], device=device)
        labels = {v.lower(): int(k) for k, v in self.model.config.id2label.items()}
        self.ent = labels['entailment']

    def __call__(self, pairs):
        if not pairs:
            return np.zeros(0)
        logits = np.asarray(self.model.predict(pairs, batch_size=32, show_progress_bar=False))
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        return (e / e.sum(axis=1, keepdims=True))[:, self.ent]


def rows_for(which, p, lists):
    if which == 'paraphrases':
        return NC.statements_paraphrases(p, lists)
    key = pd.read_parquet(DERIVED / 'labels' / ('novelty_dev_key.parquet' if which == 'dev'
                                                 else 'novelty_dev_opinion2_key.parquet'))
    df = p['df']
    return [dict(key=r.id, row=int(r.row), j=int(r.j), name=r['name'], date=df.date.iat[int(r.row)], desk=r.desk,
                 text=p['sents'][int(r.row)][int(r.j)], exclude=r.article_id) for _, r in key.iterrows()]


def main(sets, encoder_key, nli_key):
    t0 = time.time()
    p, rec, lists, store, types = NC.campus_store('cornell', 2026)
    pc = NC.PLACEBO['cornell']
    _, _, _, pstore, ptypes = NC.campus_store(pc, 2021 if pc in HELD_OUT else 2026)
    store.build_trigram_index()
    enc = NV.Encoder(encoder_key)
    nli = NLI(nli_key, enc.device)
    print(f'stores built in {time.time() - t0:.0f} s; encoder on {enc.device}', flush=True)
    for which in sets:
        t1 = time.time()
        rows = rows_for(which, p, lists)
        out = []
        for r in rows:
            f = NV.statement_features(r['text'], p['ents'][r['row']], r['name'], r['date'], store, enc, pstore,
                                      types, ptypes, exclude_article=r['exclude'], seed_key=r['key'])
            ids = store.record(r['name'], r['date'], r['exclude'], None)
            ent = np.nan
            if len(ids):
                masked = NV.mask_sentence(r['text'], p['ents'][r['row']], store.names)
                e = enc([masked] + [store.masked(int(s)) for s in ids])
                top = np.argsort(-(e[1:] @ e[0]))[:K]
                pairs = [(store.s.text.iat[int(ids[k])], r['text']) for k in top]
                ent = float(nli(pairs).max())
            f.update(key=r['key'], row=r['row'], j=r['j'], desk=r['desk'], entail_max=ent,
                     verifier_novelty=1 - ent if ent == ent else np.nan)
            out.append(f)
        res = pd.DataFrame(out)
        path = OUT / f'verifier_{which}_{encoder_key}_{nli_key}.parquet'
        res.to_parquet(path, index=False)
        secs = time.time() - t1
        meta = dict(set=which, encoder=encoder_key, nli=NLI_MODELS[nli_key], k=K, device=enc.device, n=len(res),
                    seconds=round(secs), seconds_per_statement=round(secs / max(len(res), 1), 3))
        (OUT / f'verifier_{which}_{encoder_key}_{nli_key}_meta.json').write_text(json.dumps(meta, indent=1))
        print(json.dumps(meta), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('sets', nargs='+', choices=['dev', 'dev_opinion2', 'paraphrases'])
    ap.add_argument('--encoder', choices=sorted(NV.ENCODERS), default='mpnet')
    ap.add_argument('--nli', choices=sorted(NLI_MODELS), default='deberta')
    a = ap.parse_args()
    main(a.sets, a.encoder, a.nli)
