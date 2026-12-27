"""How much novelty's development results depend on the random placebo draw (Dec 25).

For each Cornell development statement (the 140 labelled items, the paraphrases and the first reports) this
compares the statement with every sentence of its placebo pool. From those similarities it gets the highest
one in each of 200 random draws, and the exact average of that highest value over all draws of the same size
(expected_max). First it checks that the saved draw reproduces the saved features.

Output, numbers and keys only: novelty/placebo_draws_cornell.npz and placebo_draws_cornell.parquet.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/novelty_placebo_draw.py
"""
import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts/09_collapse_wild'))

import novelty_cornell as NC  # noqa: E402
import verifier_cornell as VC  # noqa: E402
from src.collapse_wild import entity_novelty as NV  # noqa: E402
from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402

DRAWS = 200


def expected_max(sims, k):
    """The exact average of the highest of k values drawn without replacement from `sims`."""
    x = np.sort(sims)[::-1]
    n = len(x)
    w, out = k / n, 0.0
    for r in range(n - k + 1):
        out += w * x[r]
        if r < n - k:
            w *= (n - r - k) / (n - r - 1)
    return float(out)


def main():
    t0, out = time.time(), DERIVED / 'novelty'
    p, _, lists, store, types = NC.campus_store('cornell', 2026)
    _, _, _, ps, pt = NC.campus_store('dartmouth', 2021)
    enc = NV.Encoder('mpnet')
    saved = {'dev': 'features_dev_mpnet', 'dev_opinion2': 'verifier_dev_opinion2_mpnet_deberta',
             'paraphrases': 'features_paraphrases_mpnet', 'first_reports': 'features_first_reports_mpnet'}
    rows, draws = [], []
    for which, f in saved.items():
        f = pd.read_parquet(out / f'{f}.parquet').set_index('key')
        st = NC.statements_first_reports(p, lists, store) if which == 'first_reports' else VC.rows_for(which, p, lists)
        for r in st:
            v = f.loc[r['key']]
            pool = ps.window_by_type(r['date'], pt, types.get(r['name']))
            k = min(int(v.record_n), len(pool), NV.NOVELTY['placebo_max'])
            e = enc([NV.mask_sentence(r['text'], p['ents'][r['row']], store.names)] + [ps.masked(int(s)) for s in pool])
            sims = e[1:] @ e[0]
            seed = int(hashlib.sha1(f"{NV.SEED}|{r['key']}".encode()).hexdigest()[:8], 16)
            rep = sims[np.random.default_rng(seed).choice(len(pool), size=k, replace=False)].max()
            rng = np.random.default_rng([20261225, len(rows)])
            draws.append([sims[rng.choice(len(pool), size=k, replace=False)].max() for _ in range(DRAWS)])
            rows.append(dict(set=which, key=r['key'], pool=len(pool), k=k, sim_record=v.sim_record,
                             saved=v.sim_placebo, reproduced=float(rep), expected=expected_max(sims, k)))
        print(which, len(st), f'{time.time() - t0:.0f} s', flush=True)
    d = pd.DataFrame(rows)
    d.to_parquet(out / 'placebo_draws_cornell.parquet', index=False)
    np.savez_compressed(out / 'placebo_draws_cornell.npz', draws=np.array(draws))
    sd = np.array(draws).std(1)
    print('largest gap from saved', float((d.saved - d.reproduced).abs().max()))
    print('expected vs mean of draws', float((d.expected - np.array(draws).mean(1)).abs().max()))
    print('sd of the placebo maximum by draw: median', round(float(np.median(sd)), 3), 'p90', round(float(np.quantile(sd, .9)), 3))
    print('record_n k quantiles', d.k.quantile([.1, .25, .5, .75]).tolist(), 'pool median', d.pool.median())


if __name__ == '__main__':
    main()
