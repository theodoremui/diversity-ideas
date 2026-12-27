"""Draw 40 more Cornell opinion statements for novelty development (decision of Dec 24, 2026).

The first 100 development items (novelty_dev) held only 20 usable opinion statements, 5 of them already
stated, which is too few to choose a verifier for opinion writing. This set adds 40 opinion statements drawn
exactly as novelty_dev drew its general opinion items (draw_labels.draw_statements on the column tier,
2018 to 2021, balanced by year, at most one statement per article), with a new seed and with every article
already in novelty_dev left out. Items get IDs starting with E so they never clash with the D items.

draw_labels.py is frozen at the first freeze, so this script imports it and changes nothing in it. Like every
Cornell set, it may be labelled and used freely for development; it is not a test set.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_dev_extra.py
Then label it with:
    uv run --frozen python scripts/09_collapse_wild/label_app.py data/derived/09_collapse_wild/labels/novelty_dev_opinion2_items.json
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts/09_collapse_wild'))

import draw_labels as DL  # noqa: E402

NAME, N, YEARS = 'novelty_dev_opinion2', 40, [2018, 2019, 2020, 2021]


def main():
    campus = 'cornell'
    p, lists, rec, R = DL.load_campus_data(campus, 2026)
    df = p['df']
    used = set(pd.read_parquet(DL.LABELS / 'novelty_dev_key.parquet').article_id)
    rng = DL.rng_for(NAME)
    items, keys = [], []
    for y, n in DL.balanced(N, YEARS).items():
        for i, j, name, text in DL.draw_statements(campus, p, rec, lists, DL.scored(df, [y], 'opinion'), n, rng,
                                                   'statement', used):
            it, k = DL.novelty_item(R, df, i, j, name, text, 'general_opinion', campus)
            items.append(it), keys.append(k)
    for it, k, iid in zip(items, keys, DL.item_ids('E', len(items), rng)):
        it['id'] = k['id'] = iid
    sha = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:12]
    DL.write_set(NAME, items, keys, DL.NOVELTY_LABELS, DL.NOVELTY_INSTRUCTIONS,
                 extra=dict(draw_script='draw_dev_extra.py', draw_script_sha=sha, excludes='novelty_dev articles'))


if __name__ == '__main__':
    main()
