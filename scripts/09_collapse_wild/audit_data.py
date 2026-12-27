"""Data audit for leakage and quality problems (counts only; no article text is printed or scored).

Uses metadata columns only (URLs, content hashes, dates, sections, flags) for every year, so nothing
here reads or scores held-out text. Checks, per paper campus and desk:
  1. cross_desk: news articles that are also in the opinion archive (same canonical or original URL, or the
     same content hash), and news URLs or sections that look like opinion. Such pieces would put an opinion
     piece's own names into the news lists it is scored against.
  2. duplicates: articles left after drop_reuploads that share a content hash or a URL with another.
  3. dates: missing dates, date precision coarser than a day, and URLs whose /YYYY/MM/ disagrees with the
     published year and month (a misdated piece can move across the release date).
  4. flags: extraction status and review flags.
Output: data/derived/09_collapse_wild/audit/data_audit.json and a printed summary.

Usage: uv run --frozen --group collapse-wild python scripts/09_collapse_wild/audit_data.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pandas as pd

from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, drop_reuploads
from src.collapse_wild.study_settings import PAPER_CAMPUSES

COLS = ['article_id', 'canonical_url', 'original_url', 'content_hash', 'duplicate_group', 'published', 'year',
        'month', 'date_precision', 'date_source', 'section', 'subsection', 'genre', 'extraction_status',
        'review_flags']
URL_DATE = re.compile(r'/(20\d\d)/(\d\d)/')
OPINION_URL = re.compile(r'/(opinion|opinions|op-ed|oped|editorial|editorials|letters?|columns?|viewpoints?)(/|$)', re.I)


def load(folder, campus):
    fs = sorted((folder / 'articles' / campus).glob('*.parquet'))
    df = pd.concat([pd.read_parquet(f, columns=COLS) for f in fs], ignore_index=True)
    df['date'] = pd.to_datetime(df.published, errors='coerce')
    return df


def norm_url(u):
    if not isinstance(u, str):
        return None
    u = re.sub(r'^https?://(www\.)?', '', u.strip().lower())
    return re.sub(r'[?#].*$', '', u).rstrip('/')


def audit(campus):
    op, nw = load(OPINION_DIR, campus), load(NEWS_DIR, campus)
    out = {}
    op_urls = set(op.canonical_url.map(norm_url)) | set(op.original_url.map(norm_url))
    op_urls.discard(None)
    op_hash = set(op.content_hash.dropna())
    nw_u = nw.canonical_url.map(norm_url)
    nw_o = nw.original_url.map(norm_url)
    same_url = nw_u.isin(op_urls) | nw_o.isin(op_urls)
    same_hash = nw.content_hash.isin(op_hash)
    looks_op_url = nw.canonical_url.fillna('').str.contains(OPINION_URL) | nw.original_url.fillna('').str.contains(OPINION_URL)
    looks_op_sec = (nw.section.fillna('').str.contains('opinion', case=False) |
                    nw.genre.fillna('').str.contains('opinion|editorial|column|letter', case=False))
    flag = same_url | same_hash | looks_op_url | looks_op_sec
    out['news_n'] = len(nw)
    out['cross_desk'] = dict(same_url=int(same_url.sum()), same_hash=int(same_hash.sum()),
                             opinion_like_url=int(looks_op_url.sum()), opinion_like_section=int(looks_op_sec.sum()),
                             any=int(flag.sum()), any_by_year={int(k): int(v) for k, v in nw[flag].year.value_counts().sort_index().items()})
    out['cross_desk_ids'] = sorted(nw.loc[flag, 'article_id'].astype(str))
    for name, df in (('opinion', op), ('news', nw)):
        d = drop_reuploads(df.assign(date=df.date))
        h = d.content_hash.dropna()
        u = d.canonical_url.map(norm_url).dropna()
        url_date = d.canonical_url.fillna('').str.extract(URL_DATE)
        has = url_date[0].notna()
        mism = has & ((url_date[0].astype(float) != d.year) | (url_date[1].astype(float) != d.month))
        cross_release = has & mism & (
            (pd.to_datetime(url_date[0] + '-' + url_date[1] + '-01', errors='coerce') < '2022-12-01') !=
            (d.date < '2022-12-01'))
        out[name] = dict(
            n=len(df), after_reuploads=len(d),
            dup_hash=int(h.duplicated(keep=False).sum()), dup_url=int(u.duplicated(keep=False).sum()),
            missing_date=int(d.date.isna().sum()),
            precision=dict(Counter(d.date_precision.fillna('none'))),
            date_source=dict(Counter(d.date_source.fillna('none')).most_common(6)),
            url_with_date=int(has.sum()), url_date_mismatch=int(mism.sum()),
            url_date_mismatch_across_release=int(cross_release.sum()),
            extraction_status=dict(Counter(d.extraction_status.fillna('none'))),
            review_flags=dict(Counter(f for fl in d.review_flags.dropna() for f in (list(fl) if not isinstance(fl, str) else [fl])).most_common(8)))
    return out


def main():
    res = {c: audit(c) for c in PAPER_CAMPUSES}
    path = DERIVED / 'audit' / 'data_audit.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(res, indent=1, default=str))
    for c, r in res.items():
        print(c, 'news', r['news_n'], 'cross_desk', {k: v for k, v in r['cross_desk'].items() if k != 'any_by_year'})
        print('   cross_desk by year', r['cross_desk']['any_by_year'])
        for d in ('opinion', 'news'):
            x = r[d]
            print('  ', d, {k: x[k] for k in ('n', 'after_reuploads', 'dup_hash', 'dup_url', 'missing_date',
                                               'url_with_date', 'url_date_mismatch', 'url_date_mismatch_across_release')})
            print('      precision', x['precision'], 'status', x['extraction_status'])
            print('      flags', x['review_flags'])
    print('wrote', path)


if __name__ == '__main__':
    main()
