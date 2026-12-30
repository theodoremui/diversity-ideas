"""Collect article pages from each newspaper's configured sections."""

import asyncio
import gzip
import io
import json
import re
from collections import Counter, defaultdict
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from ..config.newspaper_sites import SITES, api_url
from ..parsing.article_extraction import Excluded, ParseError, extract, merge_sections, parsed_date
from ..parsing.metadata import publication
from ..storage.progress_store import MAX_PAGE, pack, stamp
from .publisher_client import Client, FetchError, backoff


def listing(site, page, row, *, soup=None):
    """Return article links and the next publisher-provided listing page."""
    if soup is None:
        soup = BeautifulSoup(page.body, 'lxml')
    if page.forbids('nofollow', soup):
        raise ParseError('publisher nofollow directive')
    links = []
    for node in soup.select(site.listing):
        if node.find_parent(['nav', 'footer', 'aside']) or node.find_parent(class_=re.compile(r'sidebar|related|recommended')):
            continue
        if 'nofollow' in [x.lower() for x in node.get('rel', [])]:
            continue
        url = site.url(node.get('href', ''), page.url)
        if site.is_article(url):
            links.append((url, row['section'] or site.section, 'article'))
    pages = {}
    # Keep linked later pages even if an intervening listing cannot be fetched.
    section = urlsplit(row['series']).path.rstrip('/')
    for node in soup.select('a[href], link[rel~=next][href]'):
        if 'nofollow' in [x.lower() for x in node.get('rel', [])]:
            continue
        url = site.url(node.get('href', ''), page.url)
        if not url or url == page.url:
            continue
        label = node.get_text(' ', strip=True).casefold()
        query = parse_qs(urlsplit(url).query)
        path = urlsplit(url).path.rstrip('/')
        number = ''
        if path == section:
            number = query.get('page', query.get('paged', ['']))[0]
            if not number and ('next' in node.get('rel', []) or 'next' in node.get('class', [])
                               or label.startswith('next')):
                number = str(row['page'] + 1)
        elif match := re.fullmatch(re.escape(section) + r'/(?:page/)?(\d+)', path):
            number = match.group(1)
        if number.isascii() and number.isdecimal() and int(number) > row['page']:
            pages.setdefault(int(number), url)
    if not links and not pages:
        raise ParseError('no article links found in listing')
    return list(dict.fromkeys(links)), sorted(pages.items())


def card_dates(site, page, *, soup=None):
    """Collect dates only from the card containing the exact article link."""
    selectors = {
        'cornell': 'span.dateline', 'dartmouth': 'span.dateline',
        'upenn': '.combo-line > span', 'uoregon': '.catlist-date .time-wrapper',
    }
    if site.key not in selectors:
        return {}
    if soup is None:
        soup = BeautifulSoup(page.body, 'lxml')
    dates = defaultdict(set)
    for node in soup.select(site.listing):
        card = node.find_parent('article')
        url = site.url(node.get('href', ''), page.url)
        if not card or not site.is_article(url):
            continue
        values = {parsed_date(el.get_text(' ', strip=True), site)
                  for el in card.select(selectors[site.key])}
        values = {value for value in values if len(value) == 10}
        if len(values) == 1:
            dates[url].update(values)
    return {url: next(iter(values)) for url, values in dates.items() if len(values) == 1}


def wordpress(site, page, row):
    if page.forbids('nofollow'):
        raise ParseError('publisher nofollow directive')
    entries = json.loads(page.body)
    if not isinstance(entries, list):
        raise ParseError('invalid WordPress response')
    links = []
    dates = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        url = site.url(entry.get('link', ''))
        labels = [site.api_categories[c] for c in entry.get('categories', []) if c in site.api_categories]
        if not site.api_categories:
            labels = ['Archive search']
        if labels and site.is_article(url):
            links.extend((url, label, 'article') for label in labels)
            date = parsed_date(entry.get('date'), site)
            if len(date) == 10:
                dates[url] = date
    pages = page.headers.get('x-wp-totalpages', '')
    more = int(pages) > row['page'] if pages.isdigit() else len(entries) == 100
    next_url = api_url(site, row['page'] + 1) if more else ''
    return links, next_url, dates


def sitemap(site, page):
    if page.forbids('nofollow'):
        raise ParseError('publisher nofollow directive')
    try:
        body = page.body
        if body.startswith(b'\x1f\x8b'):
            with gzip.GzipFile(fileobj=io.BytesIO(body)) as source:
                body = source.read(MAX_PAGE + 1)
            if len(body) > MAX_PAGE:
                raise ParseError('sitemap exceeds memory limit')
        root = ElementTree.fromstring(body)
    except (ValueError, OSError, EOFError, ElementTree.ParseError, DefusedXmlException) as exc:
        raise ParseError('invalid sitemap') from exc
    root_name = root.tag.split('}')[-1]
    if root_name not in {'sitemapindex', 'urlset'}:
        raise ParseError('invalid sitemap root')
    index = root_name == 'sitemapindex'
    links = []
    for entry in root:
        fields = {child.tag.split('}')[-1]: (child.text or '').strip() for child in entry}
        url = site.url(fields.get('loc', ''))
        if index and url and url != page.url:
            links.append((url, site.section, 'sitemap'))
        elif not index and site.is_article(url):
            links.append((url, 'Archive search', 'article'))
    return links, ''


def seed(store, site, *, refresh=False):
    with store.change():
        for path, label in site.sections.items():
            store.enqueue(site, path, kind='listing', section=label, series=path, refresh=refresh)
        if site.api_categories or site.layout in {'wordpress', 'sno', 'aggie'}:
            store.enqueue(site, api_url(site, 1), kind='api', series='api', refresh=refresh)
        if site.sitemap:
            store.enqueue(site, site.sitemap, kind='sitemap', series=site.sitemap, refresh=refresh)


def listing_dates(db, school, url):
    return {row[0] for row in db.execute(
        'SELECT published FROM listing_dates WHERE school=? AND url=?', (school, url))}


def update_article(store, site, url, label, date, parent):
    db = store.db
    prior = store.lookup(site.key, url)
    if not prior:
        return
    if date:
        changed = db.execute(
            """INSERT INTO listing_dates VALUES(?,?,?,?)
               ON CONFLICT(school,url,parent) DO UPDATE SET published=excluded.published
               WHERE listing_dates.published<>excluded.published""",
            (site.key, url, parent, date),
        ).rowcount
    else:
        changed = 0
    if not prior['article_id']:
        if changed and prior['reason'] == 'no publication date':
            db.execute("UPDATE urls SET status='queued',attempts=0,next_at=0 WHERE id=?", (prior['id'],))
        return
    if not changed and label == 'Archive search':
        return
    record = store.article(prior['article_id'])
    if not record:
        return
    new_label = label != 'Archive search' and label not in record['section_labels']
    if not (changed or new_label):
        return
    if new_label:
        merge_sections(site, record, [label])
    if changed:
        dates = listing_dates(db, site.key, url)
        evidence = json.loads(record['date_evidence'] or '{}')
        if evidence.get('listing') and record['original_url'] != url:
            dates.add(evidence['listing'])
        evidence.pop('listing', None)
        if len(dates) == 1:
            evidence['listing'] = next(iter(dates))
        flags = [flag for flag in record['review_flags']
                 if flag not in {'uncertain_date', 'url_date', 'conflicting_dates'}]
        try:
            published, source = publication(site, evidence, flags)
        except (ParseError, Excluded):
            record['review_flags'] = sorted(set(record['review_flags']) | {'conflicting_dates'})
        else:
            if len(dates) > 1:
                flags.append('conflicting_dates')
            record.update(published=published, date_source=source,
                          date_precision={4: 'year', 7: 'month', 10: 'day'}[len(published)],
                          date_evidence=json.dumps(evidence, sort_keys=True, ensure_ascii=False),
                          review_flags=sorted(set(flags)))
        record['extraction_status'] = 'review' if record['review_flags'] else 'verified'
    published = record['published']
    db.execute('UPDATE articles SET genre=?,published=?,year=?,month=?,data=? WHERE id=?',
               (record['genre'], published, int(published[:4]), int(published[5:7]) if len(published) >= 7 else None,
                pack(record), record['article_id']))


def save_page(store, site, row, page, start, end):
    with store.change() as db:
        db.execute('UPDATE urls SET code=?,final_url=?,retrieved=?,next_at=0 WHERE id=?',
                   (page.status, page.url, stamp(), row['id']))
        if row['kind'] == 'article':
            dates = listing_dates(db, site.key, row['url'])
            article = extract(site, page, original=row['url'], label=row['section'],
                              origin='sitemap' if row['section'] == 'Archive search' else 'listing',
                              retrieved=stamp(), listing_date=next(iter(dates)) if len(dates) == 1 else '')
            sections = [r[0] for r in db.execute(
                'SELECT DISTINCT section FROM discoveries WHERE school=? AND url=?',
                (site.key, row['url']))]
            merge_sections(site, article, sections)
            if len(dates) > 1 and 'conflicting_dates' not in article['review_flags']:
                article['review_flags'].append('conflicting_dates')
                article['extraction_status'] = 'review'
            year = int(article['published'][:4])
            if not start <= year <= end:
                db.execute("UPDATE urls SET status='excluded',reason='outside requested range' WHERE id=?", (row['id'],))
                return 'excluded'
            return store.save_article(article, row['url'])
        if row['kind'] == 'listing':
            soup = BeautifulSoup(page.body, 'lxml')
            links, pages = listing(site, page, row, soup=soup)
            dates = card_dates(site, page, soup=soup)
            if not pages and any(re.fullmatch(r'(?:load|show) more(?: (?:articles|stories|posts))?',
                                             button.get_text(' ', strip=True), re.I)
                                 for button in soup.select('button, [role=button]')):
                store.note(site.key, 'discovery gap', row['series'], 'JavaScript listing has more articles')
        elif row['kind'] == 'api':
            links, next_url, dates = wordpress(site, page, row)
            pages = [(row['page'] + 1, next_url)] if next_url else []
        elif row['kind'] == 'sitemap':
            links, _ = sitemap(site, page)
            dates = {}
            pages = []
        else:
            raise ParseError('unsupported old queue item')
        for url, label, kind in links:
            store.enqueue(site, url, parent=page.url, kind=kind, section=label,
                          series=url if kind == 'sitemap' else '',
                          priority=(20 if label == 'Archive search' else 10) if kind == 'article' else 0)
            if kind == 'article':
                update_article(store, site, url, label, dates.get(url), page.url)
        for number, next_url in pages:
            store.enqueue(site, next_url, parent=page.url, kind=row['kind'], section=row['section'],
                          series=row['series'], page=number)
        db.execute("UPDATE urls SET status='done',reason='' WHERE id=?", (row['id'],))
        return 'done'


async def run_site(store, client, site, start, end, limit=None):
    outcomes = Counter()
    sitemaps_seeded = False
    while limit is None or sum(outcomes.values()) < limit:
        row = store.db.execute("""SELECT * FROM urls WHERE school=? AND status='queued'
            AND next_at<=? ORDER BY attempts>0,priority,id LIMIT 1""", (site.key, client.clock())).fetchone()
        if not row:
            next_at = store.db.execute("SELECT min(next_at) FROM urls WHERE school=? AND status='queued'", (site.key,)).fetchone()[0]
            if next_at:
                await client.sleep(max(0, next_at - client.clock()))
                continue
            break
        with store.change() as db:
            db.execute("UPDATE urls SET status='working',attempts=attempts+1 WHERE id=?", (row['id'],))
        try:
            if row['kind'] not in {'article', 'listing', 'api', 'sitemap'}:
                raise ParseError('unsupported old queue item')
            page = await client.get(site, row['url'], kind=row['kind'])
            if not sitemaps_seeded:
                hosts = (site.domain, site.domain.removeprefix('www.'), 'www.' + site.domain.removeprefix('www.'))
                robots = store.db.execute('SELECT text FROM robots WHERE host IN (?,?,?)', hosts).fetchall()
                with store.change():
                    for entry in robots:
                        for url in re.findall(r'(?im)^\s*sitemap\s*:\s*(\S+)', entry[0] or ''):
                            store.enqueue(site, url, kind='sitemap', section='Archive search', series=url)
                sitemaps_seeded = True
            outcome = save_page(store, site, row, page, start, end)
            pause_reason = ''
        except (FetchError, ParseError, Excluded, ValueError, TypeError) as exc:
            retry = isinstance(exc, FetchError) and exc.retry and row['attempts'] + 1 < 4
            outcome = 'excluded' if isinstance(exc, Excluded) else 'queued' if retry else 'failed'
            if row['article_id'] and outcome != 'queued':
                outcome = 'accepted'  # Never discard a previously collected article.
            wait = backoff(row['attempts'] + 1, exc.wait) if retry else 0
            with store.change() as db:
                db.execute('UPDATE urls SET status=?,reason=?,next_at=?,code=? WHERE id=?',
                           (outcome, str(exc), client.clock() + wait if wait else 0,
                            exc.code if isinstance(exc, FetchError) else None, row['id']))
            pause_reason = str(exc) if isinstance(exc, FetchError) and exc.stop else ''
        outcomes[outcome] += 1
        if pause_reason:
            with store.change():
                store.note(site.key, 'paused', site.base, pause_reason)
            print(f'{site.key}: paused after {sum(outcomes.values()):,} queued attempts', flush=True)
            return 'paused'
        if sum(outcomes.values()) % 100 == 0:
            print(f"{site.key}: {sum(outcomes.values()):,} requests {dict(outcomes)}", flush=True)
    unresolved = store.db.execute(
        "SELECT count(*) FROM urls WHERE school=? AND status='failed' AND kind IN ('article','listing','api','sitemap')",
        (site.key,)).fetchone()[0]
    pending = store.db.execute("SELECT count(*) FROM urls WHERE school=? AND status='queued'", (site.key,)).fetchone()[0]
    gap = store.db.execute("SELECT 1 FROM notes WHERE school=? AND category='discovery gap'", (site.key,)).fetchone()
    result = 'limited' if pending else 'incomplete' if unresolved or gap else 'queue drained'
    print(f'{site.key}: {result}, {sum(outcomes.values()):,} queued attempts {dict(outcomes)}; '
          f'{pending:,} pending, {unresolved:,} failed URLs', flush=True)
    return result


async def run(store, schools, *, start, end, resume=False, retry=False, limit=None):
    sites = []
    results = {}
    for school in schools:
        site = SITES[school]
        if site.access != 'full':
            print(f'{school}: {site.access} only. {site.reason}', flush=True)
            results[school] = 'skipped'
            continue
        span = json.loads(store.get(f'range:{school}', 'null') or 'null')
        wider = not resume and (not span or start < int(span[0]) or end > int(span[1]))
        with store.change() as db:
            db.execute("DELETE FROM notes WHERE school=? AND category='paused'", (school,))
            if retry or not resume:
                db.execute("UPDATE urls SET status='queued',attempts=0,next_at=0 WHERE school=? AND status='failed' AND kind IN ('article','listing','api','sitemap')", (school,))
            if not resume:
                db.execute("DELETE FROM notes WHERE school=? AND category='discovery gap'", (school,))
                db.execute("UPDATE urls SET status='queued',attempts=0,next_at=0 WHERE school=? AND kind IN ('listing','api','sitemap') AND status='done'", (school,))
            if wider:
                db.execute("UPDATE urls SET status='queued',attempts=0,next_at=0 WHERE school=? AND status='excluded' AND reason IN ('outside requested range','outside collection period','outside archive period')", (school,))
            if not resume:
                store.set(f'range:{school}', json.dumps([start, end]))
        if not resume:
            seed(store, site, refresh=True)
        sites.append((site, int(span[0]), int(span[1])) if resume and span else (site, start, end))
    async with Client(store) as client:
        completed = await asyncio.gather(*(run_site(store, client, site, first, last, limit)
                                           for site, first, last in sites))
    results.update((site.key, result) for (site, _, _), result in zip(sites, completed))
    return results
