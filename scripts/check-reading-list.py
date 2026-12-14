#!/usr/bin/env python3
"""The monthly reading list must agree with the month it claims to be.

One concept a month, at most five summarized books, a reflection on the concept
and a note on each pick — all recorded in `data/reading_list_source.json` and
expanded by `scripts/build-reading-list.py` into three committed artifacts: the
data file the page renders, the PDF a reader downloads, and the fingerprint
that ties both to one decision.

Each of those can go stale on its own, and a stale one is invisible: the page
still builds, the PDF still opens, and the list on it quietly describes a cycle
that has been replaced. So this gate re-reads the source and the summaries with
the builder's own functions and fails when the data file, the PDF or the
fingerprint disagrees.

A failure here is a rebuild, not an argument:

    python3 scripts/build-reading-list.py

The list is meant to change monthly, so a cycle that belongs to a past month is
reported as a reminder rather than a failure: a gate that reds the site on the
first of the month would block deploys until the next concept is written, and
the rotation is a standing decision, not an emergency.

Usage:
  python3 scripts/check-reading-list.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILDER = REPO / "scripts" / "build-reading-list.py"
DATA = REPO / "data" / "reading_list.json"
PDF = REPO / "static" / "downloads" / "reading-list.pdf"
SHA = REPO / "static" / "downloads" / "reading-list.sha256"
PAGE = REPO / "content" / "reading-list" / "_index.md"
ARCHIVE = REPO / "data" / "reading_list_archive.json"
SHORTCODE = REPO / "layouts" / "shortcodes" / "reading-list.html"

FIELDS = ("slug", "title", "author", "url", "note")
MIN_PDF_BYTES = 8000


def month_after(month: str) -> str:
    year, mon = (int(part) for part in month.split("-"))
    return f"{year + 1:04d}-01" if mon == 12 else f"{year:04d}-{mon + 1:02d}"


def load_builder():
    spec = importlib.util.spec_from_file_location("build_reading_list", BUILDER)
    module = importlib.util.module_from_spec(spec)
    sys.modules["build_reading_list"] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    problems: list[str] = []
    builder = load_builder()

    try:
        cycle = builder.load_cycle()
        entries = builder.selected_entries(cycle)
    except ValueError as exc:
        print(f"reading-list: {exc}")
        print("reading-list: fix data/reading_list_source.json, then rerun "
              "`python3 scripts/build-reading-list.py`")
        return 1

    # A cycle written ahead of its month must still be a cycle, and it must be
    # the month after this one: a prepared March left in place through February
    # would be published by the job at the wrong boundary.
    try:
        source_data = json.loads(builder.SOURCE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        source_data = {}
    queue = source_data.get("upcoming") or []
    for item in queue:
        try:
            builder.validate_cycle(item)
            builder.selected_entries(item)
        except ValueError as exc:
            problems.append(f"the prepared cycle is invalid: {exc}")
    months = [item.get("month") for item in queue]
    if months != sorted(months) or len(set(months)) != len(months):
        problems.append(f"the upcoming queue is not in month order: {months}")
    if months and months[0] != month_after(cycle["month"]):
        problems.append(
            f"the queue starts at {months[0]}, and the month after "
            f"{cycle['month']} is {month_after(cycle['month'])}")

    # Retired cycles are the record, so they are checked like the live one:
    # a rotation must not be able to delete a month, duplicate one, or leave a
    # half-expanded entry behind.
    if ARCHIVE.exists():
        try:
            archived = json.loads(ARCHIVE.read_text(encoding="utf-8")).get("cycles") or []
        except json.JSONDecodeError as exc:
            problems.append(f"{ARCHIVE.relative_to(REPO)} is not valid JSON: {exc}")
            archived = []
        months = [item.get("month") for item in archived]
        if months != sorted(months) or len(set(months)) != len(months):
            problems.append(f"the archive is not in month order: {months}")
        if cycle["month"] in months:
            problems.append(
                f"{cycle['month']} is both the live cycle and an archived one")
        for item in archived:
            label = item.get("month", "?")
            for field in ("month", "concept", "decided", "reflection", "picks"):
                if not item.get(field):
                    problems.append(f"archived {label}: {field} is missing")
            if len(str(item.get("reflection", "")).split()) < 25:
                problems.append(f"archived {label}: the reflection is too short")
            picks = item.get("picks") or []
            if not 3 <= len(picks) <= 5:
                problems.append(f"archived {label}: {len(picks)} picks")
            for pick in picks:
                for field in ("slug", "title", "author", "url", "note"):
                    if not pick.get(field):
                        problems.append(
                            f"archived {label}: a pick has no {field} "
                            f"({pick.get('slug', '?')})")

    # The page renders this file, so it is the first thing that can drift.
    data = None
    if not DATA.exists():
        problems.append(f"{DATA.relative_to(REPO)} is missing")
    else:
        try:
            data = json.loads(DATA.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{DATA.relative_to(REPO)} is not valid JSON: {exc}")

    if data is not None:
        stored_cycle = data.get("cycle") or {}
        for field in ("month", "concept", "reflection"):
            if stored_cycle.get(field) != cycle[field]:
                problems.append(
                    f"{DATA.relative_to(REPO)} {field} is "
                    f"{stored_cycle.get(field)!r}, the source says {cycle[field]!r}")
        stored = data.get("entries") or []
        if len(stored) != len(entries):
            problems.append(
                f"{DATA.relative_to(REPO)} lists {len(stored)} entries, the "
                f"cycle gives {len(entries)}")
        for i, (have, want) in enumerate(zip(stored, entries)):
            for field in FIELDS:
                if have.get(field) != want[field]:
                    problems.append(
                        f"entry {i + 1} ({want['title']}): {field} is "
                        f"{have.get(field)!r}, the source says {want[field]!r}")
        if data.get("count") != len(entries):
            problems.append(
                f"{DATA.relative_to(REPO)} count is {data.get('count')}, "
                f"the cycle gives {len(entries)}")

    # The download itself: a real PDF, of a plausible size.
    if not PDF.exists():
        problems.append(f"{PDF.relative_to(REPO)} is missing")
    else:
        if PDF.read_bytes()[:5] != b"%PDF-":
            problems.append(f"{PDF.relative_to(REPO)} is not a PDF")
        elif PDF.stat().st_size < MIN_PDF_BYTES:
            problems.append(
                f"{PDF.relative_to(REPO)} is {PDF.stat().st_size} bytes, under "
                f"the {MIN_PDF_BYTES}-byte floor for a five-book list")

    # The fingerprint ties the two to one month's decision.
    digest = builder.fingerprint(cycle, entries)
    if not SHA.exists():
        problems.append(f"{SHA.relative_to(REPO)} is missing")
    else:
        parts = SHA.read_text(encoding="utf-8").split()
        if not parts or parts[0] != digest:
            problems.append(
                f"{SHA.relative_to(REPO)} records {parts[0] if parts else 'nothing'}, "
                f"the source gives {digest}")
        if len(parts) > 1 and parts[1] != str(len(entries)):
            problems.append(
                f"{SHA.relative_to(REPO)} records {parts[1]} entries, "
                f"the cycle gives {len(entries)}")
        if len(parts) > 2 and parts[2] != cycle["month"]:
            problems.append(
                f"{SHA.relative_to(REPO)} records {parts[2]}, "
                f"the cycle is {cycle['month']}")

    # And the page that offers it.
    if not PAGE.exists():
        problems.append(f"{PAGE.relative_to(REPO)} is missing")
    else:
        text = PAGE.read_text(encoding="utf-8")
        if "draft: true" in text:
            problems.append(f"{PAGE.relative_to(REPO)} is a draft")
        if "/downloads/reading-list.pdf" not in text + SHORTCODE.read_text(encoding="utf-8"):
            problems.append("no link to /downloads/reading-list.pdf reaches the page")

    for problem in problems:
        print(f"reading-list: {problem}")
    if problems:
        print("reading-list: rerun `python3 scripts/build-reading-list.py`")
        return 1

    # The rotation is a standing decision, so an old month is a reminder.
    current = time.strftime("%Y-%m")
    if cycle["month"] < current:
        print(f"reading-list: note: the cycle is {cycle['month']} and it is "
              f"{current}; choose next month's concept and picks in "
              f"data/reading_list_source.json, then rebuild")

    print(f"reading-list: {len(entries)} picks on {cycle['concept'].lower()} "
          f"for {cycle['month']}; data, PDF and page agree")
    print(f"coverage: {len(entries)} picks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
