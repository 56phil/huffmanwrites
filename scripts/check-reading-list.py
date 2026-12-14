#!/usr/bin/env python3
"""The reading list must agree with the summaries it claims to collect.

Three artifacts are committed for /reading-list/: the data file the page
renders from, the PDF a reader downloads, and the fingerprint that ties them to
a particular set of summaries. Each of them can go stale on its own, and a
stale one is invisible: the page still builds, the PDF still opens, and the
list on it quietly describes a shelf that has since changed.

So this gate re-derives the entries from `content/posts/summaries/` using the
builder's own parser, and fails when the data file, the PDF or the fingerprint
disagrees. It reads the fingerprint file rather than the PDF's text because the
fingerprint is the claim being made; the PDF is checked for being a real PDF
and for being big enough to hold a list.

A failure here is a rebuild, not an argument: run

    python3 scripts/build-reading-list.py

Usage:
  python3 scripts/check-reading-list.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILDER = REPO / "scripts" / "build-reading-list.py"
DATA = REPO / "data" / "reading_list.json"
PDF = REPO / "static" / "downloads" / "reading-list.pdf"
SHA = REPO / "static" / "downloads" / "reading-list.sha256"
PAGE = REPO / "content" / "reading-list.md"

FIELDS = ("title", "author", "url", "sort", "letter")
MIN_PDF_BYTES = 20000


def load_builder():
    spec = importlib.util.spec_from_file_location("build_reading_list", BUILDER)
    module = importlib.util.module_from_spec(spec)
    sys.modules["build_reading_list"] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    problems: list[str] = []
    builder = load_builder()
    entries = builder.parse_entries()
    if not entries:
        print("reading-list: parser returned no entries")
        return 1

    # The page renders this file, so it is the first thing that can drift.
    if not DATA.exists():
        problems.append(f"{DATA.relative_to(REPO)} is missing")
        data = None
    else:
        try:
            data = json.loads(DATA.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{DATA.relative_to(REPO)} is not valid JSON: {exc}")
            data = None

    if data is not None:
        stored = data.get("entries") or []
        if len(stored) != len(entries):
            problems.append(
                f"{DATA.relative_to(REPO)} lists {len(stored)} entries, the "
                f"summaries give {len(entries)}")
        for i, (have, want) in enumerate(zip(stored, entries)):
            for field in FIELDS:
                if have.get(field) != want[field]:
                    problems.append(
                        f"entry {i + 1} ({want['title']}): {field} is "
                        f"{have.get(field)!r}, the summary says {want[field]!r}")
        if data.get("count") != len(entries):
            problems.append(
                f"{DATA.relative_to(REPO)} count is {data.get('count')}, "
                f"the summaries give {len(entries)}")

    # The download itself: a real PDF, of a plausible size.
    if not PDF.exists():
        problems.append(f"{PDF.relative_to(REPO)} is missing")
    else:
        head = PDF.read_bytes()[:5]
        if head != b"%PDF-":
            problems.append(f"{PDF.relative_to(REPO)} is not a PDF")
        elif PDF.stat().st_size < MIN_PDF_BYTES:
            problems.append(
                f"{PDF.relative_to(REPO)} is {PDF.stat().st_size} bytes, "
                f"under the {MIN_PDF_BYTES}-byte floor for a list this long")

    # The fingerprint ties the two to one set of summaries.
    digest = builder.fingerprint(entries)
    if not SHA.exists():
        problems.append(f"{SHA.relative_to(REPO)} is missing")
    else:
        parts = SHA.read_text(encoding="utf-8").split()
        if not parts or parts[0] != digest:
            problems.append(
                f"{SHA.relative_to(REPO)} records {parts[0] if parts else 'nothing'}, "
                f"the summaries give {digest}")
        if len(parts) > 1 and parts[1] != str(len(entries)):
            problems.append(
                f"{SHA.relative_to(REPO)} records {parts[1]} entries, "
                f"the summaries give {len(entries)}")

    # And the page that offers it.
    if not PAGE.exists():
        problems.append(f"{PAGE.relative_to(REPO)} is missing")
    else:
        text = PAGE.read_text(encoding="utf-8")
        if "draft: true" in text:
            problems.append(f"{PAGE.relative_to(REPO)} is a draft")
        if "/downloads/reading-list.pdf" not in text + (REPO / "layouts/shortcodes/reading-list.html").read_text(encoding="utf-8"):
            problems.append("no link to /downloads/reading-list.pdf reaches the page")

    for problem in problems:
        print(f"reading-list: {problem}")
    if problems:
        print("reading-list: rerun `python3 scripts/build-reading-list.py`")
        return 1

    print(f"reading-list: {len(entries)} entries, data, PDF and page agree")
    print(f"coverage: {len(entries)} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
