"""Aggregate reports. No article text, titles, bylines or individual URLs."""

import csv
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime
from html import escape
from statistics import median
from zoneinfo import ZoneInfo

from ..baseline.baseline_dates import source_dates
from ..archives.dpla_catalog import issue_counts
from ..config.newspaper_sites import SITES, active_desk, year_month_day, years
from ..storage.progress_store import unpack


def public_detail(detail):
    """Keep evidence for individual pages in the private audit trail."""
    # Some research notes append a body digest, source digest and search URL
    # to the general finding. Group the findings across those pages.
    detail = re.split(
        r"\s+Body SHA-256 [0-9a-f]{64}\b", detail, maxsplit=1, flags=re.IGNORECASE
    )[0]
    detail = re.sub(r"(?i)\b(?:https?://|www\.)\S+", "[link]", detail)
    detail = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[contact]", detail)
    return re.sub(r"(?i)\b[0-9a-f]{64}\b", "[digest]", detail)


def write_csv(path, rows, columns=None):
    rows = list(rows)
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(
            f, fieldnames=columns or list(rows[0]), lineterminator="\n"
        )
        out.writeheader()
        out.writerows(rows)


def percentile(values, q):
    if not values:
        return None
    values = sorted(values)
    return values[round(q * (len(values) - 1))]


def inventory_reports(db, path):
    for filename, query in (
        ("inventory", "SELECT * FROM sources ORDER BY file"),
        (
            "inventory_dates",
            """SELECT school AS institution, count(*) AS legacy_rows,
               count(d.ordinal) AS checked,
               count(*) FILTER (WHERE date_precision='day') AS supported_days,
               count(*) FILTER (WHERE date_source='printed_header') AS header_days,
               count(*) FILTER (WHERE date_source='permalink' AND date_precision='day') AS permalink_days,
               count(*) FILTER (WHERE day=1) AS recorded_first,
               count(*) FILTER (WHERE day=1 AND date_comparison='matches') AS confirmed_first,
               count(*) FILTER (WHERE day=1 AND date_comparison='different_day') AS different_day,
               count(*) FILTER (WHERE day=1 AND date_precision IS NOT 'day') AS unresolved_first,
               count(*) FILTER (WHERE date_comparison IN ('year_conflict','month_conflict','day_conflict')) AS calendar_conflicts,
               count(*) FILTER (WHERE date_comparison='non_article_url') AS non_article_urls
               FROM legacy LEFT JOIN legacy_dates d USING(file,ordinal)
               GROUP BY school ORDER BY school""",
        ),
        (
            "inventory_monthly",
            """SELECT school,year,month,count(*) AS historical_rows,
            count(DISTINCT url) AS unique_urls,sum(day=1) AS recorded_first
            FROM legacy GROUP BY school,year,month ORDER BY school,year,month""",
        ),
    ):
        result = db.execute(query)
        write_csv(
            path / (filename + ".csv"),
            (dict(r) for r in result),
            [c[0] for c in result.description],
        )


def coverage_tables(store, groups, as_of, audited=()):
    db = store.db
    catalog, catalog_conflicts = issue_counts(db)
    indexed = {school for school, _, _ in catalog}
    counts = Counter()
    legacy = Counter()
    recovered = Counter()
    present = defaultdict(set)
    baseline = defaultdict(set)
    matched_ids = set()
    flags = Counter()
    words = defaultdict(list)
    missing = Counter()
    unresolved = Counter()
    statuses = defaultdict(Counter)
    failures = Counter()
    failed_kinds = Counter()
    extraction = Counter()
    historical = Counter()
    reviewed = {row["article_id"]: row["review_flags"] for row in audited}
    for r in db.execute(
        "SELECT school,year,month,count(*) AS n FROM legacy_only GROUP BY school,year,month"
    ):
        historical[r["school"], r["year"], r["month"]] = r["n"]
    reasons = defaultdict(Counter)
    checked = {
        (r["school"], r["month"]): r["source"]
        for r in db.execute("SELECT * FROM months")
    }
    for r in db.execute("SELECT school,year,month,alias FROM legacy"):
        k = r["school"]
        legacy[k, r["year"], r["month"]] += 1
        baseline[k].add(r["alias"])
    for r in db.execute("""
        SELECT school,kind,url,alias,status,article_id,reason,code,
        (SELECT min(published) FROM listing_dates d WHERE d.school=u.school AND d.url=u.url) AS listed
        FROM urls u"""):
        k = r["school"]
        status = r["status"]
        statuses[k][status] += 1
        if r["article_id"]:
            present[k].add(r["alias"])
            # A migrated page can have a different current path and canonical
            # while a verified duplicate still links it to the old inventory.
            if r["alias"] in baseline[k]:
                matched_ids.add(r["article_id"])
        if status in {"failed", "queued", "working"}:
            kind = ""
            if status == "failed":
                reasons[k][public_detail(r["reason"])] += 1
                if r["kind"] != "article":
                    kind = "discovery"
                elif (
                    SITES[k].access != "full"
                    or r["code"] in {401, 403, 451}
                    or any(
                        p in r["reason"].lower()
                        for p in (
                            "robots",
                            "permission",
                            "challenge",
                            "restricted",
                            "noarchive",
                            "nofollow",
                        )
                    )
                ):
                    kind = "access"
                elif r["code"] == 200:
                    kind = "extraction"
                else:
                    kind = "retrieval"
                failed_kinds[k, kind] += 1
            if r["kind"] != "article":
                unresolved[k] += 1
            else:
                d = r["listed"] or year_month_day(r["url"])
                if len(d) >= 7:
                    failures[k, int(d[:4]), int(d[5:7])] += 1
                    if kind == "extraction":
                        extraction[k, int(d[:4]), int(d[5:7])] += 1
    for r in db.execute("SELECT school,year,month,url,alias FROM legacy"):
        if r["alias"] not in present[r["school"]]:
            missing[r["school"], r["year"], r["month"]] += 1
    for r in db.execute("SELECT school,year,month,id,data FROM articles ORDER BY id"):
        k, y, m = r["school"], r["year"], r["month"]
        a = unpack(r["data"])
        issues = reviewed.get(r["id"], a["review_flags"])
        counts[k, y, m] += 1
        words[k, y].append(a["word_count"])
        if (
            r["id"] not in matched_ids
            and SITES[k].alias(a["canonical_url"]) not in baseline[k]
            and SITES[k].alias(a["original_url"]) not in baseline[k]
        ):
            recovered[k, y, m] += 1
        for label, condition in {
            "missing_byline": not a["byline"],
            "uncertain_date": a["date_precision"] != "day",
            "conflicting_dates": "conflicting_dates" in a["review_flags"],
            "fixed_import_time": "fixed_import_time" in a["review_flags"],
            "archive_date_check": "archive_date_check" in a["review_flags"],
            "confirmed_clock_offsets": bool(
                json.loads(a["date_evidence"]).get("local_clock_fields")
            ),
            "possible_omission": "possible_omission" in a["review_flags"],
            "possible_syndication": "possible_syndication" in a["review_flags"],
            "first_day": a["published"].endswith("-01") and len(a["published"]) == 10,
            "short": a["word_count"] < 80,
            "flagged": bool(issues),
            "shorter_than_legacy": "shorter_than_legacy" in issues,
            "longer_than_legacy": "longer_than_legacy" in issues,
            "duplicate_group": r["id"] in groups,
            "ocr": a["ocr_status"] != "none",
            "source_mismatch": not a["source_matches"],
        }.items():
            flags[k, y, label] += bool(condition)
    annual, monthly, quality, limitations = [], [], [], []
    for k, site in SITES.items():
        stats = statuses[k]
        notes = store.db.execute(
            "SELECT category,detail FROM notes WHERE school=? AND category IN ('paused','pagination','archive','archive gap','pilot gap') ORDER BY category,detail",
            (k,),
        ).fetchall()
        issues = [public_detail(site.reason)] if site.reason else []
        issues.extend(
            sorted({public_detail(n["detail"]) for n in notes}.difference(issues))
        )
        if unresolved[k]:
            issues.append(f"{unresolved[k]:,} discovery pages unresolved")
        if not stats["done"] and not issues:
            issues.append("No completed discovery pages")
        limitations.append(
            {
                "institution": k,
                "newspaper": site.name,
                "access": site.access,
                "accepted": stats["accepted"],
                "historical_only": sum(
                    n for (school, _, _), n in historical.items() if school == k
                ),
                "duplicates": stats["duplicate"],
                "excluded": stats["excluded"],
                "failed": stats["failed"],
                **{
                    f"{kind}_failures": failed_kinds[k, kind]
                    for kind in ("access", "retrieval", "extraction", "discovery")
                },
                "pending": stats["queued"] + stats["working"],
                "processed_pages": stats["done"],
                "unresolved_pages": unresolved[k],
                "limitations": " | ".join(issues),
                "top_failures": " | ".join(
                    f"{n:,} {reason}"
                    for reason, n in sorted(
                        reasons[k].items(), key=lambda item: (-item[1], item[0])
                    )[:4]
                ),
            }
        )
        for y in years():

            def total(counter, k=k, y=y):
                return sum(counter[k, y, m] for m in [None, *range(1, 13)])

            rows = words[k, y]
            annual.append(
                {
                    "institution": k,
                    "year": y,
                    "articles": total(counts),
                    "legacy_rows": total(legacy),
                    "historical_only": total(historical),
                    "new_urls": total(recovered),
                    "missing_legacy_rows": total(missing),
                    "unresolved_dated_urls": total(failures),
                    "unknown_month": counts[k, y, None],
                    "library_issue_records": total(catalog) if k in indexed else None,
                    "library_date_conflicts": total(catalog_conflicts)
                    if k in indexed
                    else None,
                }
            )
            quality.append(
                dict(
                    institution=k,
                    year=y,
                    articles=len(rows),
                    p10_words=percentile(rows, 0.1),
                    median_words=median(rows) if rows else None,
                    p90_words=percentile(rows, 0.9),
                    **{
                        label: flags[k, y, label]
                        for label in [
                            "missing_byline",
                            "uncertain_date",
                            "conflicting_dates",
                            "fixed_import_time",
                            "archive_date_check",
                            "confirmed_clock_offsets",
                            "possible_omission",
                            "possible_syndication",
                            "first_day",
                            "short",
                            "flagged",
                            "shorter_than_legacy",
                            "longer_than_legacy",
                            "duplicate_group",
                            "ocr",
                            "source_mismatch",
                        ]
                    },
                    unresolved_dated_urls=total(failures),
                    dated_extraction_failures=total(extraction),
                )
            )
            for m in range(1, 13):
                month = f"{y:04}-{m:02}"
                observed = counts[k, y, m]
                evidence = checked.get((k, month))
                # An empty web category cannot resolve indexed print issues.
                # Keep the original API result for audit and allow a later
                # independent archive check to supersede it.
                web_only = "/wp-json/wp/v2/posts?" in (evidence or "")
                pending_print = not observed and web_only and catalog[k, y, m] > 0
                if month > as_of[:7]:
                    state = "future"
                elif observed:
                    state = "observed"
                elif (
                    evidence
                    and not pending_print
                    and not (failures[k, y, m] or legacy[k, y, m] or counts[k, y, None])
                    and month < as_of[:7]
                ):
                    state = "verified_empty"
                else:
                    state = "incomplete"
                monthly.append(
                    {
                        "institution": k,
                        "month": month,
                        "articles": observed,
                        "legacy_rows": legacy[k, y, m],
                        "historical_only": historical[k, y, m],
                        "new_urls": recovered[k, y, m],
                        "missing_legacy_rows": missing[k, y, m],
                        "unresolved_dated_urls": failures[k, y, m],
                        "library_issue_records": catalog[k, y, m]
                        if k in indexed
                        else None,
                        "library_date_conflicts": catalog_conflicts[k, y, m]
                        if k in indexed
                        else None,
                        "state": state,
                        "print_review_pending": pending_print,
                        "open_month": month == as_of[:7],
                        "empty_evidence": (
                            "publisher category total" if web_only else "archive check"
                        )
                        if state == "verified_empty"
                        else "",
                    }
                )
    return annual, monthly, quality, limitations


def render_html(annual, monthly, quality, limitations, cutoff, sampled):
    """Static, portable HTML with keyboard-accessible monthly drill-downs."""
    views = [
        (
            "articles",
            "Accepted articles",
            "Current articles that passed extraction, including flagged records.",
        ),
        (
            "new_urls",
            "New URLs",
            "Accepted articles whose addresses were absent from the original extracts after matching known migrations.",
        ),
        (
            "legacy_rows",
            "Legacy rows",
            "All original records, including repeated URLs. Dates here reflect the original extracts.",
        ),
        (
            "missing_legacy_rows",
            "Unmatched rows",
            "Original rows without an accepted match. These include held, moved and non-article addresses.",
        ),
        (
            "historical_only",
            "Historical only",
            "Older local copies without a current match. These stay outside accepted counts.",
        ),
        (
            "unresolved_dated_urls",
            "Unresolved URLs",
            "Pending and failed article URLs with a known year and month, including access holds.",
        ),
    ]
    cells = {(r["institution"], r["year"]): r for r in annual}
    by_month = defaultdict(list)
    for r in monthly:
        by_month[r["institution"], int(r["month"][:4])].append(r)
    maximum = max(1, max(r["articles"] for r in annual))
    total = sum(r["articles"] for r in annual)
    pending = sum(r["pending"] for r in limitations)
    new = sum(r["new_urls"] for r in annual)
    failed = sum(r["failed"] for r in limitations)
    details = {
        f"{SITES[r['institution']].college} · {r['year']}": (
            f"Median {r['median_words']:g} words · 10th–90th percentiles {r['p10_words']:,}–{r['p90_words']:,} words · "
            f"{r['missing_byline']:,} missing bylines · {r['flagged']:,} flagged · {r['dated_extraction_failures']:,} dated extraction failures"
            if r["articles"]
            else "No accepted articles for this year."
        )
        for r in quality
    }
    phase = "Collection in progress" if pending else "Validated snapshot"
    for r in annual:
        if n := r.get("library_issue_records"):
            name = f"{SITES[r['institution']].college} · {r['year']}"
            details[name] += (
                f" · Library catalog lists {n:,} issue records"
                f" ({r['library_date_conflicts']:,} date conflicts). "
                "Issue records do not count as articles or verify empty months."
            )
            pending_months = [
                datetime.strptime(item["month"], "%Y-%m").strftime("%b")
                for item in by_month[r["institution"], r["year"]]
                if item.get("print_review_pending")
            ]
            if pending_months:
                details[name] += (
                    f" Print checks remain open for {', '.join(pending_months)} "
                    "despite zero online results."
                )
    desk = active_desk()
    title = f"Campus {desk} archive"
    papers = "16 newspapers" if desk == "opinion" else f"{len(SITES)} newspapers"
    css = """
    *{box-sizing:border-box}body{margin:0;background:#f6f5ef;color:#192e34;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
    main{margin:0 auto;max-width:1600px;padding:3.5vw}h1,h2{font-family:Georgia,serif;font-weight:normal;line-height:1.1}
    h1{font-size:clamp(38px,5vw,76px);letter-spacing:-.035em;margin:10px 0}
    h2{font-size:32px;margin:42px 0 8px}p{max-width:90ch}header{border-top:6px solid #134c49;padding:18px 0}
    .kicker,small{text-transform:uppercase;font-size:12px;font-weight:600;letter-spacing:.1em;color:#365650}
    .stats{display:flex;gap:22px;flex-wrap:wrap;padding:18px 0;border-block:1px solid #a8b7b1}
    .stats div{flex:1;min-width:150px}.stats strong{font:37px Georgia,serif;display:block}
    .scroll{overflow:auto}table{border-spacing:0;width:100%;font-variant-numeric:tabular-nums;font-size:13px}
    th,td{padding:8px 10px;border-bottom:1px solid #d2dbd5;text-align:right}th{text-align:right;white-space:nowrap}
    th:first-child{text-align:left;position:sticky;left:0;background:#f6f5ef;z-index:1}td:last-child{max-width:510px}
    .map{border-spacing:2px}.map td{padding:0;border:0;min-width:48px}.map th{border:0;padding:4px}
    .map button{border:0;width:100%;height:35px;font:inherit;cursor:pointer;background:inherit;color:inherit}
    .map button:focus-visible,.map button:hover,.map button[aria-pressed=true]{outline:3px solid #bd5c2a;outline-offset:-3px}
    .map button:focus-visible,.gaps .map button[aria-pressed=true]{outline-color:#142c31;box-shadow:inset 0 0 0 5px white}
    .b0{background:#e4e3dd;color:#50565b}.b1{background:#daede4}.b2{background:#a3d8c8}.b3{background:#5eb4a4}
    .b4{background:#237c79;color:white}.b5{background:#125052;color:white}
    .legend{display:flex;gap:14px;align-items:center;flex-wrap:wrap;font-size:13px}
    .legend i{display:inline-block;width:22px;height:12px}.left{text-align:left}
    .views:not([hidden]){display:flex;gap:6px;flex-wrap:wrap;margin:17px 0 10px}
    .views button{padding:8px 13px;border:1px solid #92aba4;border-radius:4px;background:none;
      color:#163e3d;cursor:pointer;font:600 14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
    .views button[aria-pressed=true]{color:white;background:#134c49;border-color:#134c49}
    .views button:focus-visible{outline:3px solid #bd5c2a;outline-offset:2px}
    #measure-help{font-size:14px;min-height:1.5em;margin:8px 0 12px}
    #detail .active td,#detail .active th{background:#e0f1ea;font-weight:600}
    .gaps .b1{background:#f5e6d6}.gaps .b2{background:#efd0ae}.gaps .b3{background:#df9d64}
    .gaps .b4{background:#a54d21}.gaps .b5{background:#743219}
    #detail{background:white;border-left:4px solid #167269;padding:16px;margin-top:16px}
    #detail table{min-width:750px}#detail th:first-child{background:white}
    footer{margin-top:44px;border-top:1px solid #b6bdb4;padding:12px 0;font-size:13px}
    @media print{main{padding:0}*{print-color-adjust:exact}.map td{min-width:0}th,td{padding:2px}.scroll{overflow:visible}table{font-size:9px}}
    """
    parts = [
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · 2010–2026</title><style>{css}</style></head>
    <body><main><header><small>{phase} &nbsp; / &nbsp; January 2010 – December 2026</small>
    <h1>{title}</h1><p>Coverage through {escape(cutoff)}. Counts reflect extracted articles across {papers}.
    Gaps remain where retrieval or verification was incomplete. Only aggregates are shown.</p></header>
    <div class="stats">"""
    ]
    for label, value in [
        ("Accepted articles", total),
        ("New URLs", new),
        ("Pending URLs", pending),
        ("Unavailable URLs", failed),
        ("Random audit sample", sampled),
    ]:
        parts.append(f"<div><small>{label}</small><strong>{value:,}</strong></div>")
    parts.append(
        """</div><h2>Publication years</h2>
    <p>Select any cell to inspect its months. A dash means zero for the selected measure.
    Only an independent archive check can establish a month without """
        + desk
        + """ articles.</p>
    <div id="measures" class="views" role="group" aria-label="Compare annual coverage" hidden>"""
        + "".join(
            f'<button type="button" aria-pressed="{str(i == 0).lower()}" aria-controls="annual" '
            f'data-help="{escape(help_text)}">{escape(label)}</button>'
            for i, (_, label, help_text) in enumerate(views)
        )
        + f"""</div><p id="measure-help" aria-live="polite">{views[0][2]}</p>
        <div id="annual"><div class="legend">Lower <span>"""
        + "".join(f'<i class="b{i}"></i>' for i in range(1, 6))
        + """</span> Higher &nbsp; · &nbsp; Each view uses its own square-root color scale.</div>
        <div class="scroll"><table class="map" aria-label="Accepted articles"><thead><tr><th scope="col">Institution</th>"""
    )
    parts.extend(f'<th scope="col">{y}</th>' for y in years())
    parts.append('<th scope="col">Total</th></tr></thead><tbody>')
    data = {}
    for k, site in SITES.items():
        parts.append(f'<tr><th scope="row">{escape(site.college)}</th>')
        for y in years():
            entry = cells[k, y]
            n = entry["articles"]
            band = math.ceil(5 * math.sqrt(n / maximum))
            name = f"{site.college} · {y}"
            data[name] = [
                [
                    r["articles"],
                    r["legacy_rows"],
                    r["historical_only"],
                    r["new_urls"],
                    r["missing_legacy_rows"],
                    r["unresolved_dated_urls"],
                    r["state"] + (" (open)" if r["open_month"] else ""),
                ]
                for r in by_month[k, y]
            ]
            parts.append(
                f'<td class="b{band}"><button type="button" data-name="{escape(name)}" '
                f'data-values="{",".join(str(entry[field]) for field, _, _ in views)}" '
                f'aria-label="{escape(name)}, {n} articles" aria-pressed="false">{n or "–"}</button></td>'
            )
        parts.append(f"<th>{sum(cells[k, y]['articles'] for y in years()):,}</th></tr>")
    parts.append("""</tbody></table></div></div><div id="detail" aria-live="polite" class="scroll">Select a year above for monthly counts.</div>
    <p>Observed months can still contain gaps. A verified empty month requires an explicit archival check.
    Unresolved dated URLs use publisher indexes and URL dates. Counts can understate gaps for undated links.</p>
    <h2>Access and discovery</h2><div class="scroll"><table><thead><tr><th>Newspaper</th><th>Accepted</th>
    <th>Historical only</th><th>Aliases</th><th>Excluded</th><th>Pending</th><th>Access held</th><th>Other failures</th><th class="left">Coverage notes</th></tr></thead><tbody>""")
    for r in limitations:
        detail = r["limitations"] or r["top_failures"] or "No known access failure"
        parts.append(
            f'<tr><th scope="row">{escape(r["newspaper"])}</th>'
            + "".join(
                f"<td>{r[c]:,}</td>"
                for c in [
                    "accepted",
                    "historical_only",
                    "duplicates",
                    "excluded",
                    "pending",
                    "access_failures",
                ]
            )
            + f"<td>{r['failed'] - r['access_failures']:,}</td>"
            + f'<td class="left">{escape(detail)}</td></tr>'
        )
    parts.append("""</tbody></table></div><h2>Comparison and quality</h2>
    <p>Historical-only text appears separately and is excluded from accepted counts. New URLs are absent from the original extracts after accounting for known address changes.
    Missing rows count historical records with no accepted match, including non-article URLs. Flags identify records for review.</p>
    <div class="scroll"><table><thead><tr><th>Institution</th><th>Legacy rows</th><th>New URLs</th><th>Missing rows</th>
    <th>Missing byline</th><th>Uncertain date</th><th>Under 80 words</th><th>In duplicate group</th><th>Flagged</th></tr></thead><tbody>""")
    for k, site in SITES.items():
        parts.append(f'<tr><th scope="row">{escape(site.college)}</th>')
        for source, cols in [
            (annual, ["legacy_rows", "new_urls", "missing_legacy_rows"]),
            (
                quality,
                [
                    "missing_byline",
                    "uncertain_date",
                    "short",
                    "duplicate_group",
                    "flagged",
                ],
            ),
        ]:
            for col in cols:
                parts.append(
                    f"<td>{sum(r[col] for r in source if r['institution'] == k):,}</td>"
                )
        parts.append("</tr>")
    parts.append(
        """</tbody></table></div><footer>Private research collection · The manifest tracks the January 2027 refresh for late postings.
    Audit selection uses a fixed seed and up to three articles per populated cell, plus flagged records.</footer></main>
    <script>const cells="""
        + json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace(
            "<", "\\u003c"
        )
        + ";const details="
        + json.dumps(details, ensure_ascii=True, separators=(",", ":")).replace(
            "<", "\\u003c"
        )
        + """;
    const buttons=document.querySelectorAll('button[data-name]');
    const columns=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    const rows=['Articles','Legacy rows','Historical only','New URLs','Unmatched rows','Unresolved dated URLs','Status'];
    const measures=document.getElementById('measures');
    const choices=Array.from(measures.querySelectorAll('button'));
    const annual=Array.from(buttons,b=>b.dataset.values.split(',').map(Number));
    let view=0;
    buttons.forEach(b=>b.addEventListener('click',()=>{
      buttons.forEach(x=>{x.setAttribute('aria-pressed',String(x===b));x.tabIndex=x===b?0:-1});
      const box=document.getElementById('detail'),name=b.dataset.name,table=document.createElement('table');
      box.replaceChildren();const header=document.createElement('strong');header.textContent=name;
      const stats=document.createElement('p');stats.textContent=details[name];box.append(header,stats,table);
      [ ['Month',...columns], ...rows.map((label,i)=>[label,...cells[name].map(v=>v[i].replace?v[i].replace('_',' '):v[i])]) ].forEach((cells,j)=>{
        const tr=table.insertRow();if(j===[1,4,2,5,3,6][view])tr.className='active';
        cells.forEach((v,i)=>{const c=document.createElement(i&&j?'td':'th');c.textContent=v;tr.append(c)})});
    }));
    buttons.forEach((b,i)=>b.addEventListener('keydown',event=>{
      const offset={ArrowUp:-17,ArrowDown:17,ArrowLeft:-1,ArrowRight:1}[event.key];
      if(!offset || !buttons[i+offset] || (Math.abs(offset)===1 && Math.floor(i/17)!==Math.floor((i+offset)/17)))return;
      event.preventDefault();buttons[i+offset].focus();buttons[i+offset].click();
    }));
    choices.forEach((choice,j)=>choice.addEventListener('click',()=>{
      view=j;
      choices.forEach(c=>c.setAttribute('aria-pressed',String(c===choice)));
      const values=annual.map(v=>v[j]),high=Math.max(1,...values);
      const fmt=n=>n.toLocaleString('en-US');
      document.getElementById('measure-help').textContent=fmt(values.reduce((a,b)=>a+b,0))+' total. '+choice.dataset.help;
      document.getElementById('annual').classList.toggle('gaps',j===3||j===5);
      document.querySelector('.map').setAttribute('aria-label',choice.textContent);
      buttons.forEach((b,i)=>{
        const n=values[i];b.textContent=n||'–';
        b.parentElement.className='b'+Math.ceil(5*Math.sqrt(n/high));
        b.setAttribute('aria-label',b.dataset.name+', '+n+' '+choice.textContent.toLowerCase());
      });
      document.querySelectorAll('.map tbody tr').forEach((tr,i)=>{
        tr.lastElementChild.textContent=fmt(values.slice(17*i,17*i+17).reduce((a,b)=>a+b,0))});
      document.querySelector('.map button[aria-pressed=true]').click();
    }));
    const first=[...buttons].find(b=>b.textContent!=='–')||buttons[0];first.click();
    choices[0].click();measures.hidden=false;
    </script></body></html>"""
    )
    return "".join(parts)


def extraction_methods(db):
    """Share of accepted articles by extraction rule, per paper and year."""
    totals = Counter()
    rules = Counter()
    for r in db.execute("SELECT school,year,data FROM articles"):
        method = unpack(r["data"])["extraction_method"]
        totals[r["school"], r["year"]] += 1
        rules[r["school"], r["year"], method] += 1
    return [
        {
            "institution": k,
            "year": y,
            "extraction_method": method,
            "articles": n,
            "share": round(n / totals[k, y], 4),
        }
        for (k, y, method), n in sorted(rules.items())
    ]


def write_reports(store, path, groups, audited):
    path.mkdir(exist_ok=True)
    cutoff = (
        datetime.fromisoformat(store.get("updated", store.get("created")))
        .astimezone(ZoneInfo("America/Los_Angeles"))
        .date()
        .isoformat()
    )
    inventory_reports(store.db, path)
    dates = source_dates(store.db)
    write_csv(
        path / "source_dates.csv",
        (dict(r) for r in dates),
        [col[0] for col in dates.description],
    )
    tables = coverage_tables(store, groups, cutoff, audited)
    results = defaultdict(Counter)
    for r in audited:
        counts = results[r["institution"], r["year"]]
        counts["sampled"] += r["sampled"]
        counts["sampled_flagged"] += bool(r["sampled"] and r["review_flags"])
        counts["additional_review"] += not r["sampled"]
        counts["source_matches"] += r["source_matches"]
        counts["passed"] += r["outcome"] == "passed"
        counts["review"] += r["outcome"] == "review"
    summary = []
    for row in tables[0]:
        counts = results[row["institution"], row["year"]]
        if counts["sampled"] != min(3, row["articles"]):
            raise ValueError("Incomplete institution-year audit sample")
        summary.append(
            {
                "institution": row["institution"],
                "year": row["year"],
                "articles": row["articles"],
                **{
                    k: counts[k]
                    for k in (
                        "sampled",
                        "sampled_flagged",
                        "additional_review",
                        "source_matches",
                        "passed",
                        "review",
                    )
                },
            }
        )
    write_csv(path / "audit.csv", summary)
    sampled = sum(row["sampled"] for row in summary)
    for name, table in zip(("coverage", "monthly", "quality", "limitations"), tables):
        write_csv(path / f"{name}.csv", table)
    write_csv(
        path / "extraction_methods.csv",
        extraction_methods(store.db),
        ["institution", "year", "extraction_method", "articles", "share"],
    )
    (path / "coverage.html").write_text(
        render_html(*tables, cutoff, sampled), encoding="utf-8"
    )
    return cutoff
