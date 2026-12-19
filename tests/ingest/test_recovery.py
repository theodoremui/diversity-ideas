import json
import shutil
from unittest.mock import patch

import pytest

from src.ingest.opinions.quality.integrity_checks import check_frontier
from src.ingest.opinions.parsing.article_extraction import ParseError
from src.ingest.opinions.archives.clipping_recovery import clip_text, recover, recover_clip, verify_empty
from src.ingest.opinions.storage.progress_store import Store

CLIPPING = {
    "institution": "ucsd",
    "source": "https://archive.example.test/issue/19",
    "title": "A garden at last",
    "section": "Opinion",
    "published": "2014-04",
    "file": "letter.txt",
    "byline": "Test Writer",
    "authors": ["Test Writer"],
}


def test_recover_local_issue_month(tmp_path):
    (tmp_path / "letter.txt").write_text(
        "Our college has chosen to build a new community garden.\n\nLet us see it through."
    )
    manifest = tmp_path / "clippings.json"
    manifest.write_text(json.dumps([CLIPPING]))
    with Store(tmp_path / "out") as db:
        recover(db, manifest)
        recover(db, manifest)
        rows = list(db.db.execute("SELECT * FROM articles"))
        assert len(rows) == 1
        record = db.article(rows[0]["id"])
        assert record["date_precision"] == "month" and record["published"] == "2014-04"
        assert len(record["paragraphs"]) == 2
        assert (
            record["source_archive"] == CLIPPING["source"]
            and record["ocr_status"] == "none"
        )
        assert "archive_review" in record["review_flags"]
        with pytest.raises(ParseError, match="authorization"):
            recover_clip(db, {**CLIPPING, "institution": "princeton"}, tmp_path)
        with pytest.raises(ValueError, match="contains records"):
            verify_empty(db, "ucsd", "2014-04", "archive URL")
        verify_empty(db, "ucsd", "2014-05", "archive URL")
        check_frontier(db)


def test_local_ocr_only_when_needed(tmp_path):
    with patch("src.ingest.opinions.archives.clipping_recovery.tool") as fake:
        path = tmp_path / "scan.pdf"
        with pytest.raises(ParseError):
            clip_text(path, {}, tmp_path)
        config = {"page": 3, "crop": [50, 70, 400, 500]}
        fake.return_value = "body text that is clear and readable " * 18
        assert clip_text(path, config, tmp_path)[1] == "pdf_text"
        assert fake.call_count == 1
        fake.reset_mock()
        fake.side_effect = ["", "", "a local transcription"]
        assert clip_text(path, config, tmp_path) == (
            "a local transcription",
            "local_ocr",
        )
        assert [a.args[0] for a in fake.call_args_list] == [
            "pdftotext",
            "pdftoppm",
            "tesseract",
        ]


@pytest.mark.skipif(
    not all(shutil.which(x) for x in ("tesseract", "pdftotext", "pdftoppm")),
    reason="optional OCR commands",
)
def test_local_scanned_pdf_smoke(tmp_path):
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1560, 400), "white")
    ImageDraw.Draw(img).text(
        (90, 80),
        "The school garden is growing.\nMore students visit each morning.",
        fill="black",
        font=ImageFont.load_default(size=60),
        spacing=25,
    )
    path = tmp_path / "issue.pdf"
    img.save(path, resolution=300)
    text, method = clip_text(path, {"page": 1, "crop": [0, 0, 1560, 400]}, tmp_path)
    assert method == "local_ocr" and "school garden" in text.lower()


def test_ordered_image_recovery_links_to_failed_url(tmp_path):
    from PIL import Image

    from src.ingest.opinions.config.newspaper_sites import SITES

    site = SITES["ucsd"]
    Image.new("RGB", (500, 600), "white").save(tmp_path / "layout.png")
    url = site.url("/2014/04/15/illustrated/")
    entry = {
        **CLIPPING,
        "publisher_url": url,
        "published": "2014-04-15",
        "file": "layout.png",
        "regions": [[0, 0, 200, 100], [100, 300, 200, 100]],
    }
    with Store(tmp_path / "out") as s:
        with s.change() as db:
            s.enqueue(site, url)
            db.execute("UPDATE urls SET status='failed',reason='missing text'")
        with patch(
            "src.ingest.opinions.archives.clipping_recovery.tool",
            side_effect=[
                "Our campus needs a new garden.",
                "Please attend the next public hearing.",
            ],
        ):
            a = recover_clip(s, entry, tmp_path)
        assert a["paragraphs"] == [
            "Our campus needs a new garden.",
            "Please attend the next public hearing.",
        ]
        assert a["ocr_status"] == "review" and a["canonical_url"] == url
        assert s.lookup(site.key, url)["status"] == "accepted"
        assert s.db.execute("select count(*) from urls").fetchone()[0] == 1
        assert recover_clip(s, entry, tmp_path) == a
        check_frontier(s)
        with pytest.raises(ParseError, match="outside"):
            clip_text(tmp_path / "layout.png", {"regions": [[901, 2, 4, 8]]}, tmp_path)
        with pytest.raises(ParseError, match="matching article"):
            recover_clip(
                s, {**entry, "publisher_url": "https://external.test/other"}, tmp_path
            )


def test_reviewed_ocr_requires_exact_counts(tmp_path):
    (tmp_path / "scan.jpg").write_bytes(b"an image")
    entry = {
        **CLIPPING,
        "file": "scan.jpg",
        "ocr_corrections": [{"from": "|", "to": "I", "count": 2}],
    }
    with (
        Store(tmp_path / "private") as store,
        patch(
            "src.ingest.opinions.archives.clipping_recovery.clip_text",
            return_value=("| like the garden. | hope to visit.", "local_ocr"),
        ),
    ):
        a = recover_clip(store, entry, tmp_path)
        assert a["body"] == "I like the garden. I hope to visit."
        assert "corrected_ocr" in a["review_flags"] and a["ocr_status"] == "review"
        assert (
            store.db.execute(
                "select count(*) from notes where category='OCR corrections'"
            ).fetchone()[0]
            == 1
        )
        entry["ocr_corrections"][0]["count"] = 3
        with pytest.raises(ParseError, match="reviewed token counts"):
            recover_clip(store, entry, tmp_path)
