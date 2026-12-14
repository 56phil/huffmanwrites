#!/usr/bin/env python3
"""Decide next month's reading-list concept, on the last day of this one.

The list rotates monthly (see `content/reading-list/_index.md` and
`data/reading_list_source.json`), and the rule is that a month's concept is
chosen at the end of the month before. That is a decision with a date attached,
which is exactly the kind that gets forgotten, so
`com.huffmanwrites.reading-list-cycle` runs this on the last day of every month.

What lives here is everything about the decision except the prose: whether the
job is due, which month it is deciding for, the pool it may choose from, the
prompt the writer receives, and the validation that stands between a model
draft and `data/reading_list_source.json`. The writer is `claude -p` in the
runner; the build, the gates, the commit and the push are also the runner's, so
a cycle the writer could not have validated is never taken on its word.

Validation is the builder's own, plus two rules the builder does not carry:
prose in the source file never reaches the site's prose gates, so a quotation
mark or a fourth em dash is refused here instead. The runner re-checks the
finished text with `check-emdashes.py` and `check-prepositions.py` before it
builds.

Usage:
  python3 scripts/reading-list-cycle.py --check              # due? exit 0 / 3
  python3 scripts/reading-list-cycle.py --prompt 2027-01     # the writer's brief
  python3 scripts/reading-list-cycle.py --apply /tmp/c.json 2027-01
"""

from __future__ import annotations

import argparse
import calendar
import importlib.util
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILDER = REPO / "scripts" / "build-reading-list.py"
SOURCE = REPO / "data" / "reading_list_source.json"
ARCHIVE = REPO / "data" / "reading_list_archive.json"
SUMMARIES = REPO / "content" / "posts" / "summaries"

CATCHUP_DAYS = 3


def builder():
    spec = importlib.util.spec_from_file_location("build_reading_list", BUILDER)
    module = importlib.util.module_from_spec(spec)
    sys.modules["build_reading_list"] = module
    spec.loader.exec_module(module)
    return module


def month_of(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def next_month(month: str) -> str:
    year, mon = (int(part) for part in month.split("-"))
    return f"{year + 1:04d}-01" if mon == 12 else f"{year:04d}-{mon + 1:02d}"


def last_day(month: str) -> date:
    year, mon = (int(part) for part in month.split("-"))
    return date(year, mon, calendar.monthrange(year, mon)[1])


def due(today: date, source_month: str) -> tuple[bool, str, str]:
    """(due, target month, why). One decision a month, plus a short catch-up.

    On the last day of the month it decides for the month after. If the Mac was
    asleep at the scheduled minute, the first days of the next month still count
    — but only while the source file has not been rotated, because a cycle that
    is already current must not be replaced by a second decision.
    """
    current = month_of(today)
    # A cycle can be written ahead of its month (January was set in December at
    # Philip's request). When the source is already ahead, the last day of the
    # old month must not regenerate the month that is already published: that
    # would archive a cycle nobody has read yet and replace it with a second
    # January.
    if source_month > current:
        return False, "", f"the cycle is already {source_month}"
    if today == last_day(current):
        return True, next_month(current), "last day of the month"
    if source_month != current and today.day <= CATCHUP_DAYS:
        return True, current, "catching up a missed end-of-month run"
    return False, "", "not the end of the month"


def pool() -> list[dict]:
    return builder().parse_entries()


def archive_current(source: Path = SOURCE, archive: Path = ARCHIVE) -> "dict | None":
    """Retire the live cycle into the archive before it is replaced.

    The source file holds one current cycle and a queue, so a rotation would
    otherwise delete the month it replaces: December's gratitude list survived
    only in git history until this existed. The archived copy is the expanded
    one — titles, authors and URLs resolved at retirement — so a later rename of
    a summary slug cannot change what a past month said it held.
    """
    data = json.loads(source.read_text(encoding="utf-8"))
    current = {k: data[k] for k in ("month", "concept", "decided", "reflection")}
    entries = builder().selected_entries(data)
    current["picks"] = [{k: e[k] for k in ("slug", "title", "author", "url", "note")}
                        for e in entries]
    try:
        stored = json.loads(archive.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        stored = {"cycles": []}
    cycles = stored.get("cycles") or []
    if any(cycle["month"] == current["month"] for cycle in cycles):
        return None
    cycles.append(current)
    cycles.sort(key=lambda cycle: cycle["month"])
    stored["cycles"] = cycles
    archive.write_text(json.dumps(stored, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
    return current


def queued(source: Path = SOURCE) -> list[dict]:
    """Cycles written ahead of their months, in the order they will be needed.

    `upcoming` is a queue rather than a slot: February can hold February's cycle
    while March already holds March's, and the job applies whichever entry names
    the month it is due for. Every entry is validated here, and the months must
    run forward, so a queue left out of order fails at the gate rather than at
    the boundary.
    """
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"{label(source)} is missing")
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label(source)} is not valid JSON: {exc}")
    items = data.get("upcoming") or []
    for cycle in items:
        builder().validate_cycle(cycle)
        builder().selected_entries(cycle)
    months = [cycle["month"] for cycle in items]
    if months != sorted(months) or len(set(months)) != len(months):
        raise ValueError(f"the upcoming queue is not in month order: {months}")
    return items


def prepared(source: Path = SOURCE, month: str | None = None) -> "dict | None":
    """The queued cycle for `month`, or the first one when no month is asked."""
    items = queued(source)
    if month is None:
        return items[0] if items else None
    for cycle in items:
        if cycle["month"] == month:
            return cycle
    return None


def apply_prepared(target: str, source: Path = SOURCE,
                   archive: Path = ARCHIVE) -> str:
    """Promote the queued cycle for `target`, and drop it from the queue."""
    data = json.loads(source.read_text(encoding="utf-8"))
    items = data.get("upcoming") or []
    match = next((cycle for cycle in items if cycle["month"] == target), None)
    if match is None:
        raise ValueError(f"no prepared cycle for {target}")
    builder().validate_cycle(match)
    builder().selected_entries(match)
    archive_current(source, archive)
    current = {k: match[k] for k in
               ("month", "concept", "decided", "reflection", "picks")}
    rest = [cycle for cycle in items if cycle["month"] != target]
    if rest:
        current["upcoming"] = rest
    source.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    return current["concept"]


def prompt(target: str, output: str) -> str:
    books = pool()
    listing = "\n".join(
        f"- {b['slug']} | {b['title']} | {b['author']}" for b in books)
    return f"""You are choosing the reading list for {target} on huffmanwrites.org.

The site summarizes books and publishes one short reading list a month: one
concept, three to five of the summarized books that genuinely speak to it, a
short reflection on the concept, and a paragraph per book arguing for its
place on that month's list. The concept for this month is yours to choose.

The pool, and the only pool you may choose from (slug | title | author):

{listing}

Read the summaries of the books you choose — `content/posts/summaries/<slug>.md`
— before writing about them. Every claim you make about a book must come from
its summary, not from memory of the book.

Rules, all of which are checked:
- "concept": one to three words, title case, a real idea worth a month (for
  example "Attention", "Repair", "Ambition"). Not a book title.
- "reflection": 70 to 130 words on why this idea matters now, in the first
  person singular, plain declarative prose. No quotations, no statistics, no
  em dashes beyond one, and no sentence that ends with a preposition.
- "picks": three to five, each an exact slug from the pool, no duplicates.
- "note": 55 to 90 words making the case for that book's place on THIS
  month's list: why the concept needs it, what it adds that the others do not,
  and where it sits in the reading order. A paragraph, not a description of the
  book. No quotations. No invented page numbers, names or dates.

Write only this JSON to {output}:

{{"concept": "...", "reflection": "...", "picks": [{{"slug": "...", "note": "..."}}]}}

Nothing else in the file, and no commentary afterwards."""


def validate(candidate: Path, target: str) -> dict:
    """The builder's rules, plus the two the source file needs of its own."""
    try:
        cycle = json.loads(candidate.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"{candidate} was not written")
    except json.JSONDecodeError as exc:
        raise ValueError(f"{candidate} is not JSON: {exc}")

    prose = [str(cycle.get("reflection", ""))]
    prose += [str(p.get("note", "")) for p in cycle.get("picks") or []]
    for text in prose:
        if re.search(r'["“”]', text):
            raise ValueError("prose carries a quotation mark; nothing in the "
                             "list may be presented as a quotation")
        if re.search(r"https?://|www\.", text):
            raise ValueError("prose carries a URL")

    merged = dict(cycle, month=target, decided=date.today().isoformat())
    builder().validate_cycle(merged)
    builder().selected_entries(merged)
    return merged


def apply(candidate: Path, target: str, source: Path = SOURCE,
          archive: Path = ARCHIVE) -> str:
    merged = validate(candidate, target)
    archive_current(source, archive)
    SOURCE.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    return merged["concept"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true",
                       help="say whether a cycle is due; exit 0 if it is")
    group.add_argument("--prompt", metavar="MONTH",
                       help="print the writer's brief for MONTH")
    parser.add_argument("--output", metavar="FILE",
                        help="the file the brief tells the writer to produce")
    group.add_argument("--apply", nargs=2, metavar=("CANDIDATE", "MONTH"),
                       help="validate a candidate and write the source file")
    group.add_argument("--prepared", metavar="MONTH",
                       help="exit 0 when a prepared cycle exists for MONTH")
    group.add_argument("--apply-prepared", metavar="MONTH",
                       help="promote the prepared cycle for MONTH")
    group.add_argument("--emit-prose", metavar="FILE",
                       help="write the cycle's prose to FILE for the prose "
                            "checkers")
    parser.add_argument("--today", metavar="YYYY-MM-DD",
                        help="pretend it is this day (for tests)")
    args = parser.parse_args(argv)

    if args.check:
        today = date.fromisoformat(args.today) if args.today else date.today()
        source_month = json.loads(SOURCE.read_text(encoding="utf-8"))["month"]
        ok, target, why = due(today, source_month)
        print(f"{'due' if ok else 'not due'} {target} — {why}".strip())
        return 0 if ok else 3

    if args.prompt:
        if not args.output:
            parser.error("--prompt needs --output, the path the writer writes")
        print(prompt(args.prompt, args.output))
        return 0

    if args.prepared:
        try:
            nxt = prepared(month=args.prepared)
        except ValueError as exc:
            print(f"reading-list-cycle: {exc}", file=sys.stderr)
            return 1
        if nxt and nxt["month"] == args.prepared:
            print(f"prepared {args.prepared} is {nxt['concept']}")
            return 0
        print(f"no prepared cycle for {args.prepared}")
        return 3

    if args.apply_prepared:
        try:
            concept = apply_prepared(args.apply_prepared)
        except ValueError as exc:
            print(f"reading-list-cycle: refused: {exc}", file=sys.stderr)
            return 1
        print(f"reading-list-cycle: applied the prepared cycle; "
              f"{args.apply_prepared} is {concept}")
        return 0

    if args.emit_prose:
        cycle = json.loads(SOURCE.read_text(encoding="utf-8"))
        prose = [cycle["reflection"]] + [p["note"] for p in cycle["picks"]]
        Path(args.emit_prose).write_text("\n\n".join(prose) + "\n",
                                         encoding="utf-8")
        return 0

    candidate, target = args.apply
    try:
        concept = apply(Path(candidate), target)
    except ValueError as exc:
        print(f"reading-list-cycle: refused: {exc}", file=sys.stderr)
        return 1
    print(f"reading-list-cycle: {target} is {concept}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
