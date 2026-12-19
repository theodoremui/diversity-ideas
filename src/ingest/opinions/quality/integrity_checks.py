"""Source audit, consistency checks and cross-publication duplicate detection."""

import heapq
import json
import re
from collections import Counter
from datetime import date
from zlib import crc32

from .. import FIRST, LAST
from ..papers import sun_archive as sun
from ..archives import wayback_recovery as wayback
from ..collect.listing_discovery import penn_clock
from ..parsing.article_extraction import publication
from ..papers.guardian_print_sections import validate_placement
from ..config.newspaper_sites import SITES, today
from ..storage.progress_store import Store, digest, unpack

AUDIT_SEED = "opinions-2010-2026/audit/v1"
NEAR_THRESHOLD = 0.75


def audit_key(article_id):
    # Sampling by the three lowest keyed hashes is uniform, independent of input
    # order, and reproducible when a Parquet partition is read on another system.
    return digest(AUDIT_SEED + "\0" + article_id)


def integrity(a):
    body = a["body"]
    d = a["published"]
    if (
        not a["title"]
        or not body
        or not a["paragraphs"]
        or not all(a["paragraphs"])
        or "\n\n".join(a["paragraphs"]) != body
        or len(body.split()) != a["word_count"]
        or digest(body) != a["content_hash"]
        or a["article_id"] != digest(a["institution"] + "\0" + a["canonical_url"])
    ):
        raise ValueError(f"Article integrity check failed for {a['article_id']}")
    original_title = a.get("publisher_title")
    if bool(original_title) != ("rendered_headline" in a["review_flags"]) or (
        original_title
        and (
            a["institution"] != "cornell"
            or sun.headline_text(original_title) != a["title"]
        )
    ):
        raise ValueError("Inconsistent publisher headline")
    if len(d) == 10:
        date.fromisoformat(d)
    elif not re.fullmatch(r"\d{4}(?:-(?:0[1-9]|1[0-2]))?", d):
        raise ValueError(f"Invalid date {d}")
    evidence = json.loads(a["date_evidence"])
    wayback.check_dates(a, evidence)
    if "search_clock" in evidence and (
        a["institution"] != "upenn"
        or evidence.get("headline_hash") != digest(a["title"])
        or a["date_source"] != "listing"
        or penn_clock(SITES["upenn"], a, evidence["search_clock"]) != d
    ):
        raise ValueError(f"Search evidence check failed for {a['article_id']}")
    if (
        not FIRST <= int(d[:4]) <= LAST
        or d > today().isoformat()
        or a["date_precision"] != {4: "year", 7: "month", 10: "day"}[len(d)]
        or a["date_source"] not in evidence
        or publication(SITES[a["institution"]], evidence, []) != (d, a["date_source"])
    ):
        raise ValueError(f"Date evidence check failed for {a['article_id']}")
    if not re.fullmatch("[a-f0-9]{64}", a["source_hash"]):
        raise ValueError("Missing source fingerprint")
    if SITES[a["institution"]].personal and not a["rights_notice"]:
        raise ValueError("Missing rights notice")


def shingles(text):
    words = re.findall(r"\w+", text.casefold())
    return {crc32(" ".join(words[i : i + 5]).encode()) for i in range(len(words) - 4)}


def duplicate_index(store: Store):
    # A small bottom-k sketch proposes candidate pairs. Only full 5-word
    # shingle Jaccard similarity can confirm them. Ubiquitous boilerplate
    # fingerprints are suppressed in the inverted index.
    index = {}
    canonical = {}
    parent = {}
    pairs = []
    ids = []

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    def link(x, y, kind, score):
        a, b = find(x), find(y)
        if a == b:
            return
        parent[max(a, b)] = min(a, b)
        parent.setdefault(min(a, b), min(a, b))
        pairs.append(
            {
                "article_id": x,
                "other_id": y,
                "relationship": kind,
                "similarity": round(score, 6),
                "alias_url": None,
            }
        )

    for row in store.db.execute("SELECT * FROM articles ORDER BY id"):
        a = unpack(row["data"])
        integrity(a)
        validate_placement(store.db, a)
        current = a["article_id"]
        if (
            current != row["id"]
            or row["hash"] != a["content_hash"]
            or row["school"] != a["institution"]
            or row["canonical"] != a["canonical_url"]
            or row["published"] != a["published"]
            or row["year"] != int(a["published"][:4])
            or row["month"]
            != (int(a["published"][5:7]) if len(a["published"]) >= 7 else None)
            or row["words"] != a["word_count"]
            or row["genre"] != a["genre"]
        ):
            raise ValueError(f"Inconsistent article index {row['id']}")
        if a["content_hash"] in canonical:
            link(current, canonical[a["content_hash"]], "exact_text", 1.0)
            continue
        canonical[a["content_hash"]] = current
        if a["word_count"] < 40:
            continue
        tokens = shingles(a["body"])
        sketch = heapq.nsmallest(24, tokens)
        hits = Counter()
        for token in sketch:
            bucket = index.get(token, ())
            if len(bucket) <= 32:
                hits.update(bucket)
        for position, overlap in hits.most_common():
            if overlap < 5:
                break
            prev = ids[position]
            if find(prev) == find(current):
                continue
            other = shingles(store.article(prev)["body"])
            score = len(tokens & other) / len(tokens | other)
            if score >= NEAR_THRESHOLD:
                link(current, prev, "near_text", score)
        for token in sketch:
            bucket = index.setdefault(token, [])
            if len(bucket) <= 32:
                bucket.append(len(ids))
        ids.append(current)
    for r in store.db.execute(
        "SELECT url,article_id FROM urls WHERE status='duplicate' ORDER BY school,url"
    ):
        parent.setdefault(r["article_id"], r["article_id"])
        pairs.append(
            {
                "article_id": r["article_id"],
                "other_id": None,
                "relationship": "canonical_alias",
                "similarity": None,
                "alias_url": r["url"],
            }
        )
    groups = {key: find(key) for key in parent}
    for pair in pairs:
        pair["duplicate_group"] = groups[pair["article_id"]]
    return groups, pairs


def baseline_lengths(store):
    """Choose the longest old version when several addresses resolve together."""
    return dict(
        store.db.execute("""
        SELECT u.article_id, max(l.chars) FROM urls u
        JOIN legacy l ON l.school=u.school AND l.alias=u.alias
        WHERE u.article_id IS NOT NULL AND l.chars>0 AND l.alias!=''
        GROUP BY u.article_id""")
    )


def compare_length(a, before):
    """Flag large changes for review without taking the older text as ground truth."""
    if not before:
        return
    body = len(a["body"])
    retained = (
        body + len(a["subtitle"] or "") + sum(map(len, a.get("publisher_notes") or []))
    )
    flag = None
    if retained < before * 0.75 and before - retained >= 750:
        flag = "shorter_than_legacy"
    elif body > before * 1.5 and body - before >= 1000:
        flag = "longer_than_legacy"
    if flag:
        a["review_flags"] = sorted(set(a["review_flags"]) | {flag})
        a["extraction_status"] = "review"


def audit_article(a, random_pick, legacy_chars=None):
    evidence = json.loads(a["date_evidence"])
    issues = set(a["review_flags"])
    if not a["source_matches"]:
        issues.add("source_mismatch")
    if not evidence.get(a["date_source"]):
        issues.add("missing_date_support")
    if a["paragraphs"][0] == a["title"]:
        issues.add("repeated_title")
    if not (issues or random_pick):
        return None
    return {
        "institution": a["institution"],
        "year": int(a["published"][:4]),
        "article_id": a["article_id"],
        "source": a["canonical_url"],
        "sampled": random_pick,
        "review_flags": sorted(issues),
        "source_hash": a["source_hash"],
        "paragraphs": len(a["paragraphs"]),
        "body_characters": len(a["body"]),
        "legacy_characters": legacy_chars,
        "source_matches": a["source_matches"],
        "date_source": a["date_source"],
        "outcome": "review" if issues else "passed",
    }


def check_frontier(store):
    if store.db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
        raise ValueError("SQLite consistency check failed")
    missing = store.db.execute("""SELECT count(*) FROM urls AS u LEFT JOIN articles AS a ON a.id=u.article_id
        WHERE (u.status IN ('accepted','duplicate') AND (
            a.id IS NULL OR a.school!=u.school OR u.kind!='article'
            OR u.canonical IS NOT a.canonical OR (u.status='accepted' AND u.url!=a.url)
            OR (u.status='duplicate' AND u.url=a.url)))
        OR (u.status IN ('failed','excluded','done') AND u.article_id IS NOT NULL)
        OR (u.status IN ('failed','excluded') AND coalesce(u.reason,'')='')
        OR (u.status NOT IN ('working','queued','accepted','duplicate','done','failed','excluded'))
        OR (u.status='done' AND u.kind='article')""").fetchone()[0]
    orphans = store.db.execute("""SELECT count(*) FROM articles AS a WHERE NOT EXISTS
        (SELECT 1 FROM urls u WHERE u.article_id=a.id AND u.url=a.url AND u.school=a.school
        AND u.status IN ('accepted','queued','working'))""").fetchone()[0]
    unknown = store.db.execute("""SELECT count(*) FROM discoveries d WHERE NOT EXISTS
        (SELECT 1 FROM urls u WHERE u.school=d.school AND u.url=d.url)""").fetchone()[0]
    if missing + orphans + unknown:
        raise ValueError(
            f"Reconciliation failed on {missing} URL(s), {orphans} article(s), {unknown} discovery edge(s)"
        )
