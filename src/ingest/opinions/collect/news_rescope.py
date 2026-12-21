"""Apply the current news scope rule to articles already in the archive.

The extractor rejects opinion pages found through news listings. Articles
saved before that rule existed stay in the archive until they are rescoped.
Rescoping reads only saved records, never the network. Each change is logged
in notes, and earlier snapshots keep the original records.
"""

import json

from ..config.newspaper_sites import SITES
from ..parsing.article_extraction import news_scope_exclusion
from ..storage.progress_store import unpack
from .crawl_queue import PENN_NEWSLETTER_NOTE, PENN_NEWSLETTER_REASON
from .listing_discovery import penn_newsletter


def rescope(store, schools, *, dry_run=False):
    """Mark saved news articles that the scope rule rejects as excluded, and
    reclassify failed URLs that a current rule recognizes as out of scope.

    Returns {school: {reason: count}}. With dry_run, nothing is written.
    """
    changed = {}
    for key in schools:
        if SITES[key].desk != "news":
            raise ValueError(f"{key} is not configured for the news desk")
        found = []
        for row in store.db.execute(
            "SELECT id, url, data FROM articles WHERE school=? ORDER BY id", (key,)
        ):
            if reason := news_scope_exclusion(unpack(row["data"])):
                found.append((row["id"], row["url"], reason))
        site = SITES[key]
        # Failures that a current rule now recognizes as out of scope.
        newsletters = [
            row["id"]
            for row in store.db.execute(
                "SELECT * FROM urls WHERE school=? AND status='failed' AND article_id IS NULL",
                (key,),
            )
            if penn_newsletter(
                site, row, row["code"], tuple(json.loads(row["redirects"] or "[]"))
            )
        ]
        counts = {}
        for _, _, reason in found:
            counts[reason] = counts.get(reason, 0) + 1
        if newsletters:
            counts[PENN_NEWSLETTER_REASON] = len(newsletters)
        changed[key] = counts
        if dry_run or not (found or newsletters):
            continue
        if newsletters:
            with store.change() as db:
                db.executemany(
                    "UPDATE urls SET status='excluded', reason=?, next_at=0 WHERE id=?",
                    [(PENN_NEWSLETTER_REASON, i) for i in newsletters],
                )
                store.note(key, "archive gap", site.base, PENN_NEWSLETTER_NOTE)
        if not found:
            continue
        with store.change() as db:
            for article_id, url, reason in found:
                # Aliases and duplicates point at the same article and leave
                # scope with it.
                db.execute(
                    """UPDATE urls SET status='excluded', reason=?, article_id=NULL
                    WHERE school=? AND article_id=?""",
                    (reason, key, article_id),
                )
                db.execute(
                    "DELETE FROM articles WHERE school=? AND id=?", (key, article_id)
                )
                store.note(key, "rescoped", url, reason)
    return changed
