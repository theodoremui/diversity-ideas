"""Ingest permitted article-level clippings. Never OCR an undivided newspaper."""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from ..parsing.article_extraction import OPINION, ParseError, build_record, clean
from ..config.newspaper_sites import SITES, today, years
from ..storage.progress_store import Store, checksum, digest, space, stamp


def tool(program, *args):
    exe = shutil.which(program)
    if not exe:
        raise RuntimeError(f"Install {program} to read this clipping")
    try:
        return subprocess.run(
            [exe, *map(str, args)], capture_output=True, check=True, timeout=120
        ).stdout.decode("utf-8", "replace")
    except subprocess.SubprocessError as e:
        raise ParseError(f"{program} failed for the specified article region") from e


def clip_text(path: Path, entry, folder):
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8"), "transcription"
    if path.suffix.lower() in {".png", ".tiff", ".tif", ".jpg", ".jpeg"}:
        if "regions" in entry:
            return read_regions(path, entry, folder), "local_ocr"
        return tool(
            "tesseract",
            path,
            "stdout",
            "-l",
            entry.get("language", "eng"),
            "--psm",
            "6",
        ), "local_ocr"
    if path.suffix.lower() != ".pdf":
        raise ParseError("Expected an article transcript, cropped image or PDF")
    crop = entry.get("crop")
    page = entry.get("page")
    if (
        not isinstance(page, int)
        or page < 1
        or not isinstance(crop, list)
        or len(crop) != 4
        or not all(isinstance(x, int) and 0 <= x <= 30000 for x in crop)
        or not 0 < crop[2] * crop[3] <= 50_000_000
    ):
        raise ParseError(
            "PDF requires one page and a 300-dpi article crop [left, top, width, height]"
        )
    args = [
        "-r",
        "300",
        "-f",
        page,
        "-l",
        page,
        "-x",
        crop[0],
        "-y",
        crop[1],
        "-W",
        crop[2],
        "-H",
        crop[3],
    ]
    body = tool("pdftotext", *args, "-nopgbrk", path, "-")
    if len(body.split()) >= 20 and "\ufffd" not in body and not entry.get("force_ocr"):
        return body, "pdf_text"
    # Render one region only if the PDF lacks a usable text layer.
    tool("pdftoppm", *args, "-singlefile", "-gray", "-png", path, folder / "clip")
    return tool(
        "tesseract",
        folder / "clip.png",
        "stdout",
        "-l",
        entry.get("language", "eng"),
        "--psm",
        "6",
    ), "local_ocr"


def read_regions(path, entry, folder):
    """OCR only the specified text boxes in reading order, excluding artwork."""
    from PIL import Image, ImageOps

    regions = entry["regions"]
    if not isinstance(regions, list) or not 1 <= len(regions) <= 100:
        raise ParseError("Specify one or more article text regions")
    paragraphs = []
    with Image.open(path) as image:
        for region in regions:
            if (
                not isinstance(region, list)
                or len(region) != 4
                or any(not isinstance(n, int) or n < 0 for n in region)
            ):
                raise ParseError(
                    "Image regions need pixel coordinates [left, top, width, height]"
                )
            x, y, w, h = region
            if (
                not 0 < w * h <= 10_000_000
                or x + w > image.width
                or y + h > image.height
            ):
                raise ParseError("Image region outside the source image or too large")
            area = image.crop((x, y, x + w, y + h)).convert("L")
            area = area.resize((2 * w, 2 * h), Image.Resampling.LANCZOS)
            clip = folder / "region.png"
            ImageOps.expand(area, border=20, fill=255).save(clip)
            paragraph = clean(
                tool(
                    "tesseract",
                    clip,
                    "stdout",
                    "-l",
                    entry.get("language", "eng"),
                    "--psm",
                    "6",
                )
            )
            if not paragraph:
                raise ParseError("Empty OCR text region")
            paragraphs.append(paragraph)
    return "\n\n".join(paragraphs)


def recover_clip(store: Store, entry: dict, base: Path):
    site = SITES[entry["institution"]]
    path = (base / entry["file"]).resolve(strict=True)
    archive = entry["source"]
    origin = urlsplit(archive)
    if (
        origin.scheme != "https"
        or not origin.hostname
        or origin.username
        or origin.password
    ):
        raise ParseError("An HTTPS archive citation is required")
    if site.access != "full" and not entry.get("permission"):
        raise ParseError(
            f"Record a separate source authorization for {site.name} before importing"
        )
    if site.personal and not entry.get("rights_notice"):
        raise ParseError("Retain the publisher's rights notice with this clipping")
    if not OPINION.search(entry["section"]):
        raise ParseError("The clipping must identify a publisher opinion section")
    title = clean(entry["title"])
    # A single issue can supply more than one article. Stable clipping identity
    # uses the page and local region identifier, never the OCR output.
    location = json.dumps(
        [entry.get("page"), entry.get("crop"), entry.get("clip_id", title)],
        sort_keys=True,
    )
    url = urlunsplit((*origin[:4], "clip-" + digest(location)[:24]))
    corrections = entry.get("ocr_corrections", [])
    if entry.get("publisher_url"):
        url = site.url(entry["publisher_url"])
        if not url or not site.is_article(url):
            raise ParseError("The publisher URL must identify a matching article")
        prior = store.lookup(site.key, url)
        if prior and prior["article_id"]:
            previous = store.article(prior["article_id"])
            if (
                previous["source_hash"] != checksum(path)
                or previous["source_archive"] != archive
                or previous["canonical_url"] != url
            ):
                raise ParseError("This publisher URL already has an accepted article")
            if not corrections:
                return previous
    (store.root / "staging").mkdir(exist_ok=True)
    space(store.root, temporary=128 * 1024**2)
    with tempfile.TemporaryDirectory(dir=store.root / "staging", prefix="ocr-") as tmp:
        raw, method = clip_text(path, entry, Path(tmp))
    paragraphs = [clean(p) for p in re.split(r"\n\s*\n", raw) if clean(p)]
    if corrections:
        if method != "local_ocr" or not isinstance(corrections, list):
            raise ParseError(
                "Corrections require OCR output and a list of reviewed tokens"
            )
        tokens = [p.split() for p in paragraphs]
        for correction in corrections:
            old, new = correction["from"], correction["to"]
            expected = correction["count"]
            if (
                not old
                or not new
                or len(old.split()) != 1
                or len(new.split()) != 1
                or not isinstance(expected, int)
                or expected < 1
                or sum(p.count(old) for p in tokens) != expected
            ):
                raise ParseError("OCR output differs from the reviewed token counts")
            tokens = [[new if t == old else t for t in p] for p in tokens]
        paragraphs = [" ".join(p) for p in tokens]
    if paragraphs and paragraphs[0] == title:
        paragraphs.pop(0)
    a = build_record(
        site,
        original=url,
        canonical=url,
        final=archive if entry.get("publisher_url") else url,
        title=title,
        subtitle=entry.get("subtitle"),
        byline=entry.get("byline", ""),
        authors=entry.get("authors", []),
        paragraphs=paragraphs,
        section=entry["section"],
        subsection=entry.get("subsection", ""),
        labels=[entry["section"]],
        evidence={
            "issue": entry["published"],
            "issue_page": str(entry.get("page", "")),
            "crop": json.dumps(entry.get("crop")),
            "regions": json.dumps(entry.get("regions")),
        },
        flags=["archive_review", "corrected_ocr"]
        if corrections
        else ["archive_review"],
        method=method,
        archive=archive,
        retrieved=stamp(),
        source_hash=checksum(path),
        source_matches=False,
        rights=entry.get("rights_notice", ""),
        ocr="review" if method == "local_ocr" else "none",
    )
    with store.change() as db:
        db.execute(
            """INSERT OR IGNORE INTO urls(school,url,original,alias,kind,section,status,priority,discovered,retrieved)
                    VALUES(?,?,?,?,?,?,'accepted',20,?,?)""",
            (
                site.key,
                url,
                archive,
                site.alias(url) if entry.get("publisher_url") else url,
                "article",
                entry["section"],
                stamp(),
                stamp(),
            ),
        )
        db.execute(
            "INSERT OR IGNORE INTO discoveries VALUES(?,?,?,?,?,?)",
            (site.key, archive, url, archive, entry["section"], ""),
        )
        store.save_article(a, url)
        db.execute(
            "UPDATE urls SET retrieved=?,final_url=? WHERE school=? AND url=?",
            (a["retrieved_at"], archive, site.key, url),
        )
        if entry.get("permission"):
            store.note(site.key, "archive permission", archive, entry["permission"])
        if corrections:
            store.note(
                site.key,
                "OCR corrections",
                url,
                json.dumps(corrections, sort_keys=True),
            )
    return a


def verify_empty(store, school, month, source):
    """Record an explicit archive check, never infer a publication gap from absence."""
    if (
        not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", month)
        or int(month[:4]) not in years()
        or month >= today().isoformat()[:7]
    ):
        raise ValueError("Use a completed month in 2010–2026")
    if not source.strip():
        raise ValueError("An archival citation is required")
    y, m = map(int, month.split("-"))
    for table in ("articles", "legacy"):
        if store.db.execute(
            f"SELECT 1 FROM {table} WHERE school=? AND year=? AND (month=? OR month IS NULL) LIMIT 1",
            (school, y, m),
        ).fetchone():
            raise ValueError(
                "This period contains records or unresolved month evidence"
            )
    with store.change() as db:
        db.execute(
            "INSERT OR REPLACE INTO months VALUES(?,?,?,?)",
            (school, month, source, stamp()),
        )


def recover(store, manifest):
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ParseError("Recovery manifest must be a JSON list")
    (store.root / "staging").mkdir(exist_ok=True)
    for entry in entries:
        try:
            a = recover_clip(store, entry, manifest.parent)
        except (KeyError, TypeError, ValueError, RuntimeError, OSError) as e:
            school = (
                entry.get("institution", "unknown")
                if isinstance(entry, dict)
                else "unknown"
            )
            source = (
                entry.get("source", "unknown") if isinstance(entry, dict) else "unknown"
            )
            with store.change():
                store.note(school, "archive import failed", source, str(e))
            raise ValueError(f"Could not import {source} — {e}") from e
        print(
            f"{a['article_id']}  {a['extraction_method']}  {a['word_count']} words. Review before use."
        )
