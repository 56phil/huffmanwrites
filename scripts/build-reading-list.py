#!/usr/bin/env python3
"""Build the downloadable reading list from the summaries section.

One source, one artifact. The list is the books this site has summarized,
excluding Philip's own titles: each entry is read out of the summary's own
frontmatter (`title: "Book — Author"`) and its body heading (`# *Book*`), so a
title that is wrong on the page is wrong in the list too, rather than being
right in one place and stale in the other.

Outputs, all committed:

  data/reading_list.json                    the page reads this (Hugo data file)
  static/downloads/reading-list.pdf         the download, via pandoc + xelatex
  static/downloads/reading-list.sha256      fingerprint of the entries above

`scripts/check-reading-list.py` re-parses the corpus and fails when any of the
three disagrees with it, so adding or retitling a summary without re-running
this script turns the corpus gate red instead of shipping a stale download.

Usage:
  python3 scripts/build-reading-list.py            # rebuild all three
  python3 scripts/build-reading-list.py --dry-run  # print entries, write nothing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SUMMARIES = REPO / "content" / "posts" / "summaries"
DATA = REPO / "data" / "reading_list.json"
PDF = REPO / "static" / "downloads" / "reading-list.pdf"
SHA = REPO / "static" / "downloads" / "reading-list.sha256"

SITE = "https://www.huffmanwrites.org"
OWN_NAMES = {"Huffman", "Philip Huffman"}


def author_from(heading: str | None, fallback: str) -> str:
    """The byline line when it is one, else the frontmatter's surname.

    A summary's `### ` line is either its subtitle ("Tiny Changes, Remarkable
    Results") or its byline ("Brené Brown, 2012"). The byline is the one whose
    final comma-separated field carries a year, a century or an era marker, and
    it is preferred because the frontmatter `title:` suffix is often only a
    surname and sometimes an unaccented one ("Daring Greatly — Brene").
    """
    if not heading:
        return fallback
    head, _, tail = heading.rpartition(",")
    if head and re.search(r"\d|AD|BC|century", tail):
        return head.strip()
    return fallback


def parse_entries(root: Path = SUMMARIES) -> list[dict]:
    """Every summarized book that is not Philip's own, in surname order.

    `sort` is the summary's own `sort_key` ("Aurelius, Marcus"), which is the
    field the summaries hub already orders by, with any book title appended to
    it ("Hawking, Stephen - A Brief History of Time") cut off so ordering runs
    by author. A summary without the `"Book — Author"` shape or without a body
    `# ` heading is skipped, because guessing which half of a title is the
    author is how a list gets a wrong name in it.
    """
    entries: list[dict] = []
    for path in sorted(root.glob("*.md")):
        if path.name == "_index.md":
            continue
        text = path.read_text(encoding="utf-8")
        heading = re.search(r"^# (.+)$", text, re.M)
        byline = re.search(r"^### (.+)$", text, re.M)
        title_field = re.search(r'^title:\s*"(.*)"\s*$', text, re.M)
        sort_key = re.search(r'^sort_key:\s*"(.*)"\s*$', text, re.M)
        if not (heading and title_field) or " — " not in title_field.group(1):
            continue
        surname = title_field.group(1).rsplit(" — ", 1)[1].strip()
        if surname in OWN_NAMES:
            continue
        author = author_from(byline.group(1) if byline else None, surname)
        title = heading.group(1).strip().strip("*").strip()
        sort = (sort_key.group(1) if sort_key else surname).strip()
        sort = re.split(r"\s+-\s+", sort, maxsplit=1)[0].strip()
        entries.append({
            "title": title,
            "author": author,
            "url": f"/posts/summaries/{path.stem}/",
            "sort": sort,
            "letter": (sort[:1] or "#").upper(),
        })
    entries.sort(key=lambda e: (e["sort"].lower(), e["title"].lower()))
    return entries


def fingerprint(entries: list[dict]) -> str:
    """Hash of what the PDF and the page claim, so staleness is checkable."""
    blob = "\n".join(f"{e['title']}|{e['author']}|{e['url']}" for e in entries)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def render_markdown(entries: list[dict], generated: str) -> str:
    lines = [
        "---",
        'title: "Reading List"',
        'subtitle: "The books summarized at huffmanwrites.org"',
        f'date: "{generated}"',
        "geometry: margin=0.9in",
        "fontsize: 11pt",
        "documentclass: article",
        "colorlinks: true",
        "linkcolor: black",
        "urlcolor: black",
        'header-includes: |',
        "  \\usepackage{microtype}",
        "  \\setlength{\\parindent}{0pt}",
        "  \\setlength{\\parskip}{0.6em}",
        "---",
        "",
    ]
    letter = None
    for entry in entries:
        if entry["letter"] != letter:
            letter = entry["letter"]
            lines += ["", f"## {letter}", ""]
        lines.append(
            f"**[{entry['title']}]({SITE}{entry['url']})** — {entry['author']}"
        )
        lines.append("")
    lines += [
        "",
        f"*{len(entries)} books, generated {generated} from the summaries at "
        f"[huffmanwrites.org]({SITE}/posts/summaries/).*",
        "",
    ]
    return "\n".join(lines)


def build(dry_run: bool = False) -> int:
    entries = parse_entries()
    if not entries:
        print("error: no summaries parsed; refusing to write an empty list",
              file=sys.stderr)
        return 1
    generated = date.today().strftime("%B %-d, %Y")
    digest = fingerprint(entries)
    if dry_run:
        print(f"{len(entries)} entries, fingerprint {digest[:16]}")
        for e in entries:
            print(f"  {e['sort']:28s} {e['title'][:52]:52s} {e['author']}")
        return 0

    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({
        "generated": generated,
        "count": len(entries),
        "fingerprint": digest,
        "entries": entries,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    PDF.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "reading-list.md"
        source.write_text(render_markdown(entries, generated), encoding="utf-8")
        result = subprocess.run(
            ["pandoc", str(source), "-o", str(PDF), "--pdf-engine=xelatex"],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(result.stderr.strip() or "pandoc failed", file=sys.stderr)
            return 1

    SHA.write_text(f"{digest}  {len(entries)}  {generated}\n", encoding="utf-8")
    print(f"wrote {DATA.relative_to(REPO)}, {PDF.relative_to(REPO)} "
          f"({PDF.stat().st_size} bytes, {len(entries)} entries), "
          f"{SHA.relative_to(REPO)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="print the entries and fingerprint; write nothing")
    args = parser.parse_args(argv)
    return build(dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
