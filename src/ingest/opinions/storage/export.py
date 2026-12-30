"""Write the current article database as Parquet for analysis."""

import csv
import fcntl
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .. import LAST
from ..config.newspaper_sites import SITES, year_month_day
from .progress_store import unpack

TEXT = pa.string()
LIST = pa.list_(TEXT)
ARTICLE = pa.schema([
    ('article_id', TEXT), ('institution', TEXT), ('college', TEXT), ('newspaper', TEXT),
    ('original_url', TEXT), ('canonical_url', TEXT), ('final_url', TEXT), ('title', TEXT),
    ('publisher_title', TEXT), ('subtitle', TEXT), ('body', TEXT), ('paragraphs', LIST),
    ('publisher_notes', LIST), ('word_count', pa.int64()), ('byline', TEXT), ('authors', LIST),
    ('author_type', TEXT), ('section', TEXT), ('subsection', TEXT), ('section_labels', LIST),
    ('genre', TEXT), ('published', TEXT), ('year', pa.int16()), ('month', pa.int8()),
    ('day', pa.int8()), ('date_precision', TEXT), ('date_source', TEXT), ('modified', TEXT),
    ('date_evidence', TEXT), ('retrieved_at', TEXT), ('source_archive', TEXT),
    ('extraction_method', TEXT), ('content_hash', TEXT), ('source_hash', TEXT),
    ('source_matches', pa.bool_()), ('extraction_status', TEXT), ('review_flags', LIST),
    ('duplicate_group', TEXT), ('ocr_status', TEXT), ('rights_notice', TEXT),
])


def monthly_rows(db, school):
    counts = Counter({(year, month): count for year, month, count in db.execute(
        'SELECT year,month,count(*) FROM articles WHERE school=? GROUP BY year,month', (school,))})
    missing = Counter()
    for url, published in db.execute(
        """SELECT u.url,(SELECT min(published) FROM listing_dates d WHERE d.school=u.school AND d.url=u.url)
           FROM urls u WHERE u.school=? AND u.kind='article' AND u.status IN ('failed','queued','working')""",
        (school,),
    ):
        period = published or year_month_day(url)
        if len(period) >= 7 and period[:4].isdigit() and period[5:7].isdigit():
            missing[int(period[:4]), int(period[5:7])] += 1
    first_year = min([2010, *(year for year, _ in counts), *(year for year, _ in missing)])
    for year in range(first_year, LAST + 1):
        for month in range(1, 13):
            yield {'institution': school, 'month': f'{year}-{month:02}',
                   'articles': counts[year, month], 'unresolved_dated_urls': missing[year, month]}


def write_articles(db, school, path):
    by_hash = defaultdict(list)
    for article_id, content_hash in db.execute(
        'SELECT id,hash FROM articles WHERE school=? AND hash IS NOT NULL ORDER BY id', (school,)
    ):
        if content_hash:
            by_hash[content_hash].append(article_id)
    groups = {article_id: ids[0] for ids in by_hash.values() if len(ids) > 1 for article_id in ids}
    rows = db.execute(
        'SELECT data,year,month FROM articles WHERE school=? ORDER BY year,published,id', (school,)
    )
    count = 0
    with pq.ParquetWriter(path, ARTICLE, compression='zstd') as writer:
        for batch in iter(lambda: rows.fetchmany(512), []):
            records = []
            for data, year, month in batch:
                record = unpack(data)
                published = record['published']
                record.update(year=year, month=month, day=int(published[8:10]) if len(published) == 10 else None,
                              duplicate_group=groups.get(record['article_id']))
                records.append(record)
            writer.write_table(pa.Table.from_pylist(records, schema=ARTICLE))
            count += len(records)
    return count


def export(store, schools=None):
    """Write selected colleges without replacing other colleges' analysis files."""
    folder = store.root / 'parquet'
    folder.mkdir(exist_ok=True)
    with (folder / '.export.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        store.db.execute('BEGIN')
        try:
            schools = schools if schools is not None else [
                row[0] for row in store.db.execute('SELECT DISTINCT school FROM articles ORDER BY school')
            ]
            with tempfile.TemporaryDirectory(dir=folder) as directory:
                temp = Path(directory)
                for school in schools:
                    if school not in SITES:
                        continue
                    parquet = temp / f'{school}.parquet'
                    count = write_articles(store.db, school, parquet)
                    if not count:
                        continue
                    monthly = temp / f'{school}.monthly.csv'
                    with monthly.open('w', newline='') as file:
                        writer = csv.DictWriter(file, fieldnames=['institution', 'month', 'articles', 'unresolved_dated_urls'])
                        writer.writeheader()
                        writer.writerows(monthly_rows(store.db, school))
                    parquet.replace(folder / parquet.name)
                    monthly.replace(folder / monthly.name)
                    print(f'{school}: wrote {count:,} articles to {folder / parquet.name}', flush=True)
        finally:
            store.db.rollback()
