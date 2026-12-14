#!/usr/bin/env python3
"""Build the monthly reading list from the summaries section.

The list is a rotating subset: one concept a month, up to five summarized books
chosen because they speak to it, and a short reflection on the concept at the
top of the page. The concept is decided at the end of the month before, so
December's is chosen in November, and `data/reading_list_source.json` is the
record of that decision: month, concept, the reflection, and the picks.

Everything else is derived. Each pick names a summary; the builder reads the
summary's own frontmatter (`title: "Book — Author"`) and body heading
(`# *Book*`), so a title in the download is the title on the page. A pick that
names no summary, or a cycle that names six books, is refused rather than
silently trimmed.

Outputs, all committed:

  data/reading_list.json                    the page reads this (Hugo data file)
  static/downloads/reading-list.pdf         the download, via pandoc + xelatex
  static/downloads/reading-list.sha256      fingerprint of the cycle above

`scripts/check-reading-list.py` re-parses the corpus and fails when any of the
three disagrees with the source file, so a summary retitled, a pick removed, or
a reflection edited without re-running this script turns the corpus gate red
instead of shipping a stale download.

Usage:
  python3 scripts/build-reading-list.py            # rebuild all three
  python3 scripts/build-reading-list.py --dry-run  # print the cycle, write nothing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SUMMARIES = REPO / "content" / "posts" / "summaries"
SOURCE = REPO / "data" / "reading_list_source.json"
DATA = REPO / "data" / "reading_list.json"
PDF = REPO / "static" / "downloads" / "reading-list.pdf"
SHA = REPO / "static" / "downloads" / "reading-list.sha256"

SITE = "https://www.huffmanwrites.org"
OWN_NAMES = {"Huffman", "Philip Huffman"}
MIN_PICKS = 3
NOTE_MIN_WORDS = 25
NOTE_MAX_WORDS = 140
MAX_PICKS = 5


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

    The pool the monthly picks are drawn from. A summary without the
    `"Book — Author"` shape or without a body `# ` heading is skipped, because
    guessing which half of a title is the author is how a list gets a wrong
    name in it.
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
            "slug": path.stem,
            "title": title,
            "author": author,
            "url": f"/posts/summaries/{path.stem}/",
            "sort": sort,
            "letter": (sort[:1] or "#").upper(),
        })
    entries.sort(key=lambda e: (e["sort"].lower(), e["title"].lower()))
    return entries


def label(path: Path) -> str:
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def validate_cycle(cycle: dict) -> dict:
    """The rules a month's decision must meet. Raises ValueError with the reason."""
    month = str(cycle.get("month", ""))
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError(f"month must be YYYY-MM, got {month!r}")
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        raise ValueError(f"month {month!r} is not a real month")

    concept = str(cycle.get("concept", "")).strip()
    if not concept:
        raise ValueError("concept is empty")
    reflection = str(cycle.get("reflection", "")).strip()
    if len(reflection.split()) < 25:
        raise ValueError("reflection is too short to be a reflection")

    picks = cycle.get("picks") or []
    if not MIN_PICKS <= len(picks) <= MAX_PICKS:
        raise ValueError(
            f"{len(picks)} picks, and the list holds between {MIN_PICKS} and "
            f"{MAX_PICKS}")
    seen = set()
    for pick in picks:
        slug = str(pick.get("slug", "")).strip()
        if not slug:
            raise ValueError("a pick names no summary")
        if slug in seen:
            raise ValueError(f"{slug} is picked twice")
        seen.add(slug)
        note = str(pick.get("note", "")).strip()
        if not note:
            raise ValueError(f"{slug} has no note arguing its place on the list")
        words = len(note.split())
        if words < NOTE_MIN_WORDS:
            raise ValueError(
                f"{slug}: the note is {words} words, and each note must argue "
                f"the book's place in at least {NOTE_MIN_WORDS}")
    return cycle


def load_cycle(source: Path = SOURCE) -> dict:
    """The month's decision, read and validated."""
    try:
        cycle = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"{label(source)} is missing")
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label(source)} is not valid JSON: {exc}")
    return validate_cycle(cycle)


def selected_entries(cycle: dict, pool: list[dict] | None = None) -> list[dict]:
    """The picks, in the order the month's decision lists them, with notes."""
    pool = pool if pool is not None else parse_entries()
    by_slug = {e["slug"]: e for e in pool}
    picked: list[dict] = []
    missing = []
    for pick in cycle["picks"]:
        entry = by_slug.get(pick["slug"])
        if entry is None:
            missing.append(pick["slug"])
            continue
        picked.append(dict(entry, note=str(pick["note"]).strip()))
    if missing:
        raise ValueError("picks name no summary: " + ", ".join(missing))
    return picked


def fingerprint(cycle: dict, entries: list[dict]) -> str:
    """Hash of what the PDF and the page claim, so staleness is checkable."""
    lines = [f"{cycle['month']}|{cycle['concept']}|{cycle['reflection']}"]
    lines += [f"{e['title']}|{e['author']}|{e['url']}|{e['note']}"
              for e in entries]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def month_label(month: str) -> str:
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


def render_markdown(cycle: dict, entries: list[dict], generated: str) -> str:
    lines = [
        "---",
        f'title: "Reading List for {month_label(cycle["month"])}"',
        f'subtitle: "{cycle["concept"]}"',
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
        cycle["reflection"],
        "",
        "---",
        "",
    ]
    for entry in entries:
        lines += [
            f"**[{entry['title']}]({SITE}{entry['url']})** — {entry['author']}",
            "",
            entry["note"],
            "",
        ]
    lines += [
        f"*{len(entries)} books on {cycle['concept'].lower()}, chosen for "
        f"{month_label(cycle['month'])} from the summaries at "
        f"huffmanwrites.org, where the list changes monthly.*",
        "",
    ]
    return "\n".join(lines)


def build(dry_run: bool = False) -> int:
    try:
        cycle = load_cycle()
        entries = selected_entries(cycle)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    digest = fingerprint(cycle, entries)
    generated = date.today().strftime("%B %-d, %Y")

    if dry_run:
        print(f"{cycle['month']} — {cycle['concept']}: {len(entries)} picks, "
              f"fingerprint {digest[:16]}")
        for e in entries:
            print(f"  {e['title'][:44]:44s} {e['author'][:26]:26s} {e['note'][:60]}")
        return 0

    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({
        "cycle": {k: cycle[k] for k in ("month", "concept", "decided", "reflection")},
        "generated": generated,
        "count": len(entries),
        "fingerprint": digest,
        "entries": entries,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    PDF.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "reading-list.md"
        source.write_text(render_markdown(cycle, entries, generated),
                          encoding="utf-8")
        result = subprocess.run(
            ["pandoc", str(source), "-o", str(PDF), "--pdf-engine=xelatex"],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(result.stderr.strip() or "pandoc failed", file=sys.stderr)
            return 1

    SHA.write_text(f"{digest}  {len(entries)}  {cycle['month']}\n",
                   encoding="utf-8")
    print(f"wrote {DATA.relative_to(REPO)}, {PDF.relative_to(REPO)} "
          f"({PDF.stat().st_size} bytes, {len(entries)} picks for "
          f"{cycle['month']}), {SHA.relative_to(REPO)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="print the cycle and fingerprint; write nothing")
    args = parser.parse_args(argv)
    return build(dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
