"""Which pieces have a record complete enough to score contribution.

Contribution asks whether a sentence says something the campus record of the
past 24 months did not. If pieces are missing from that record, sentences look
new when they are not, so a piece is scored only when its record is nearly
complete. The rule is judged for each piece on its own record, section by
section, from the monthly coverage reports of the validated snapshots:

- In each section, at least `record_floor` of the dated URLs from the 24
  months before the piece's month were captured.
- In each section, at least `recent_floor` were captured in the 6 months just
  before it, because recent stories are the ones most often restated.
- News is present in every half-year of the record, at no less than
  `news_presence` of the campus's median half-year count. This catches years in
  which discovery found no news at all (Cornell before mid-2015), while
  publication breaks such as Cornell's empty January 2021 or the Daily Texan's
  quiet Mays since 2023 do not count as gaps.

These are format counts only and compute no outcome, so they may be run on any
campus and year before the frozen run.
"""

import pandas as pd

from src.collapse_wild.archive_corpus import NEWS_DIR, OPINION_DIR

RECORD_MONTHS = 24
RECENT_MONTHS = 6
FLOORS = {'record_floor': 0.95, 'recent_floor': 0.90, 'news_presence': 0.25}


def monthly_counts(folder):
    """Captured and unresolved dated URLs per campus and month, from a snapshot's report."""
    report = pd.read_csv(folder.parent / 'reports' / 'monthly.csv')
    report['ym'] = pd.PeriodIndex(report.month, freq='M')
    return report.set_index(['institution', 'ym'])[['articles', 'unresolved_dated_urls']]


def captured_share(counts, months):
    """Share of dated URLs captured over some months (1 when there were none)."""
    window = counts.reindex(months).fillna(0)
    captured = window.articles.sum()
    total = captured + window.unresolved_dated_urls.sum()
    return captured / total if total else 1.0


def record_coverage(campus, first='2016-01', last='2026-12', floors=FLOORS):
    """One row per month: the coverage of the record behind pieces published that month."""
    news = monthly_counts(NEWS_DIR).loc[campus]
    opinion = monthly_counts(OPINION_DIR).loc[campus]
    halves = news.articles.groupby([news.index.year, news.index.month > 6]).sum()
    median_half = halves[halves.index.get_level_values(0) >= 2016].median()
    rows = []
    for month in pd.period_range(first, last, freq='M'):
        record = pd.period_range(month - RECORD_MONTHS, month - 1, freq='M')
        recent = pd.period_range(month - RECENT_MONTHS, month - 1, freq='M')
        presence = min(news.articles.reindex(record[k:k + 6]).fillna(0).sum() / median_half
                       for k in range(0, RECORD_MONTHS, 6))
        rows.append({
            'campus': campus, 'month': month,
            'record_news': captured_share(news, record),
            'record_opinion': captured_share(opinion, record),
            'recent_news': captured_share(news, recent),
            'recent_opinion': captured_share(opinion, recent),
            'news_presence': presence,
        })
    table = pd.DataFrame(rows)
    table['eligible'] = (
        (table[['record_news', 'record_opinion']].min(axis=1) >= floors['record_floor'])
        & (table[['recent_news', 'recent_opinion']].min(axis=1) >= floors['recent_floor'])
        & (table.news_presence >= floors['news_presence']))
    return table
