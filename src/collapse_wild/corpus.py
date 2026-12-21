"""Loading one campus's news and opinion desks from the pinned archive snapshots."""
import json
import os
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
NEWS_DIR = ROOT / 'data/corpus/news_2010_2026/current'
OPINION_DIR = ROOT / 'data/corpus/opinions_2010_2026/current'
DERIVED = ROOT / 'data/derived/09_collapse_wild'

LOAD_COLUMNS = ['article_id', 'title', 'paragraphs', 'publisher_notes', 'word_count', 'byline', 'authors',
                'author_type', 'section', 'subsection', 'genre', 'published', 'year', 'month',
                'extraction_method', 'duplicate_group', 'review_flags', 'original_url', 'canonical_url',
                'subtitle']


def snapshot_id(folder):
    """The snapshot hash a desk's `current` link points to."""
    return json.loads((folder / 'metadata/manifest.json').read_text())['snapshot_id']


def load_desk(folder, desk, campus, first_year, last_year=None):
    """Read one desk's articles for a campus, with clean paragraphs and dates (notebook Part 1.1)."""
    files = sorted((folder / 'articles' / campus).glob('*.parquet'))
    files = [f for f in files if int(f.stem) >= first_year and (last_year is None or int(f.stem) <= last_year)]
    df = pd.concat([pd.read_parquet(f, columns=LOAD_COLUMNS) for f in files], ignore_index=True)
    df['paragraphs'] = df.paragraphs.map(lambda ps: [re.sub(r'\s+', ' ', str(p)).strip()
                                                     for p in (ps if ps is not None else [])
                                                     if str(p).strip()])
    df['authors'] = df.authors.map(lambda a: [str(x) for x in a] if a is not None else [])
    df['publisher_notes'] = df.publisher_notes.map(lambda a: [str(x) for x in a] if a is not None else [])
    df['date'] = pd.to_datetime(df.published, errors='coerce')
    df['ym'] = df.date.dt.strftime('%Y-%m')
    df['desk'] = desk
    df['subsection'] = df.subsection.fillna('(none)')
    return df


def drop_reuploads(df):
    """Keep the earliest article in each duplicate group; articles without a group are kept."""
    ordered = df.sort_values(['date', 'article_id'])
    has_group = ordered.duplicate_group.notna()
    first = ordered[has_group].drop_duplicates('duplicate_group', keep='first')
    return pd.concat([ordered[~has_group], first]).sort_values(['date', 'article_id']).reset_index(drop=True)


def semester_of(date):
    """'2023S' for January to June, '2023F' for July to December."""
    return f"{date.year}{'S' if date.month <= 6 else 'F'}"


def semester_index(sem):
    """A number that sorts semesters in time order: 2023S -> 4046, 2023F -> 4047."""
    return int(sem[:4]) * 2 + (sem[4] == 'F')
