#!/usr/bin/env python3
"""Prepare Thursday's draft of Friday's Running Bill.

WHY THIS EXISTS. Philip, 14DEC26: "Schedule the Running Bill for Thursday
morning." The column has been written by hand on Friday after a conversation
about the charge, and the conversation is the part that goes quiet: a week with
no agreed act is a week with no column, and the only thing that noticed was the
Friday 07:30 watchdog — after the deadline, with nothing to publish.

Thursday morning puts the writing a day before the review. Nothing here
publishes: the draft lands at `content/posts/essays/running-bill-<Friday>.md`
with `draft: true`, uncommitted, for Philip to read, change and publish by hand.
The skill's rule that the owner's eyes are part of the process is unchanged; what
changed is when the words are produced.

This module writes nothing itself. It answers three questions, so the runner can
be a thin shell and the logic can be tested without a model:

    --check [--today YYYY-MM-DD]     is Friday's draft due, and does one exist?
    --prompt --date YYYY-MM-DD      the writer's brief
    --validate FILE --date YYYY-MM-DD   does the draft hold the house shape?

Exit codes:
    0  due (with --check), or validation passed
    3  not due — the job exits 0 and logs why, because a guard that alerts on
       every non-run trains its reader to ignore the alert
    4  validation failed
    5  a draft already exists for that Friday. NOT a failure and never an
       overwrite: a hand edit outranks a scheduled draft, and the 18DEC26 draft
       was written three days before its first Thursday run would have fired.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ESSAYS = REPO / "content" / "posts" / "essays"
SERIES = "running-bill"
THURSDAY = 3
FRIDAY = 4
# One plate for the series, pinned. A column does not get a fresh hero each week.
PLATE_DESKTOP = "img/articles/178-running-bill_16x9.webp"
PLATE_MOBILE = "img/articles/178-running-bill_4x5.webp"
ATTRIBUTION = "*PRH | [huffmanwrites.org](https://www.huffmanwrites.org) | © Philip Huffman*"
MIN_WORDS, MAX_WORDS = 700, 1600
HOUSE_DATE = "{month} {day}, {year}"
SOURCE_DATE = re.compile(
    r"\((\d{4}),\s*(January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+(\d{1,2})\)")
PLACEHOLDERS = ("TODO", "TBD", "[insert", "XXX")


class Invalid(Exception):
    """The draft does not hold the house shape. Exit 4."""


def next_friday(today: dt.date) -> "dt.date | None":
    """The Friday this run is about: tomorrow on Thursday, today on Friday.

    Friday is included because launchd runs a missed StartCalendarInterval on
    wake; a Thursday 08:00 fire can land on Friday morning, and a draft then is
    late but useful. Any other day is not this job's business.
    """
    if today.weekday() == THURSDAY:
        return today + dt.timedelta(days=1)
    if today.weekday() == FRIDAY:
        return today
    return None


def target_path(friday: dt.date, section: Path | None = None) -> Path:
    """The draft's path. `section` is injectable so a test never reads or writes
    the real essays directory."""
    return (section or ESSAYS) / f"{SERIES}-{friday.isoformat()}.md"


def frontmatter(text: str) -> "dict[str, str]":
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    out = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip().strip('"')
    return out


def body_of(text: str) -> str:
    end = text.find("\n---", 4)
    return text[end + 4:] if end != -1 else text


def validate(path: Path, friday: dt.date) -> "list[str]":
    """Every rule the draft must hold before a person is asked to read it.

    These are the checks that would otherwise be the reviewer's first ten
    minutes: the plate, the date in the title, the closing line, the sources
    being dated inside the seven-day window, and the length. Prose that fails is
    thrown back to the writer, not passed on annotated.
    """
    problems: list[str] = []
    if not path.is_file():
        raise Invalid(f"no draft at {path}")
    text = path.read_text(encoding="utf-8")
    fm = frontmatter(text)
    body = body_of(text)

    if fm.get("draft", "").lower() != "true":
        problems.append("frontmatter does not say draft: true")
    if fm.get("featuredOnHome", "").lower() != "true":
        problems.append("frontmatter does not say featuredOnHome: true")
    if fm.get("hero_desktop") != PLATE_DESKTOP:
        problems.append(f"hero_desktop is not the series plate ({PLATE_DESKTOP})")
    if fm.get("hero_mobile") != PLATE_MOBILE:
        problems.append(f"hero_mobile is not the series plate ({PLATE_MOBILE})")
    if not fm.get("lastmod"):
        problems.append("frontmatter has no lastmod")
    date = fm.get("date", "")
    if not date.startswith(friday.isoformat()):
        problems.append(f"date is {date!r}, not the Friday {friday.isoformat()}")
    house = HOUSE_DATE.format(month=friday.strftime("%B"), day=friday.day,
                              year=friday.year)
    if house not in fm.get("title", ""):
        problems.append(f"title does not name {house}")

    words = len(body.split())
    if not (MIN_WORDS <= words <= MAX_WORDS):
        problems.append(f"{words} words, outside the column's {MIN_WORDS}-{MAX_WORDS}")

    if ATTRIBUTION not in body:
        problems.append("the closing attribution line is missing or altered")
    if "## Sources" not in body:
        problems.append("no ## Sources section")
    for mark in PLACEHOLDERS:
        if mark in text:
            problems.append(f"placeholder left in the text: {mark}")

    # The seven-day rule, checkable rather than claimed: at least one source line
    # must carry a publication date inside the week before the column runs.
    window = friday - dt.timedelta(days=7)
    dated = []
    for m in SOURCE_DATE.finditer(body):
        year, month, day = int(m.group(1)), m.group(2), int(m.group(3))
        try:
            when = dt.datetime.strptime(f"{year} {month} {day}", "%Y %B %d").date()
        except ValueError:
            continue
        dated.append(when)
    if not dated:
        problems.append("no `## Sources` line carries a house-form date "
                        "((2026, December 12))")
    elif not any(window <= when <= friday for when in dated):
        problems.append(f"no source is dated inside the seven days before "
                        f"{friday.isoformat()} (window opens {window.isoformat()})")

    return problems


def prompt(friday: dt.date, figures: Path | None, section: Path | None = None) -> str:
    """The writer's brief: the skill, the collector, the previous column."""
    path = target_path(friday, section)
    previous = sorted(ESSAYS.glob(f"{SERIES}-*.md"))
    previous = [p for p in previous if p.stem < path.stem]
    prev_line = (f"The previous installment is {previous[-1]} — read it, and do "
                 f"not repeat its charge." if previous else
                 "There is no previous installment.")
    fig_line = (f"The ledger, from `scripts/running-bill-figures.py` (run at "
                f"draft time; copy these two lines verbatim and do not "
                f"recompute them):\n\n{figures.read_text(encoding='utf-8')}"
                if figures else "")
    return f"""Read {REPO / 'skills/running-bill.md'} and follow it exactly. Then read
{REPO / 'future-pieces/running-bill-2026-12-18-plan.md'} for the standing frame.

Write one installment of The Running Bill, dated Friday {friday.isoformat()}, to
{path} — that exact path, nothing else.

{fig_line}

{prev_line}

The charge: ONE act from the seven days before {friday.isoformat()}, named in the
first sentence of its section, proved by documents you fetch now. You do not have
the owner's reading of the week, so choose the act with the strongest documentary
record and say why it is the week's charge in one sentence — he will overrule the
choice if he wants another, and that is cheaper than a week with no draft. Do not
draft two charges.

Hard rules, each of which a gate checks after you finish:
- frontmatter: title `The Running Bill: <Phrase>, {friday.strftime('%B')} {friday.day}, {friday.year}`,
  description, date `{friday.isoformat()}T07:00:00-06:00`, author Philip Huffman, the
  same value for lastmod, `draft: true`, `featuredOnHome: true`,
  hero_desktop `{PLATE_DESKTOP}`, hero_mobile `{PLATE_MOBILE}`, a hero_alt and
  hero_caption, summary, tags;
- {MIN_WORDS} to {MAX_WORDS} words;
- no more than 3 em dashes in the prose you write;
- no sentence-final preposition;
- every quotation verbatim from a page you fetched, with its translator and year
  when the work is translated, and a link to the page carrying the wording;
- never construct a URL: fetch it or cite it in prose without a link;
- `## Sources`, one line per source, each in the house APA shape and carrying the
  item's publication date as `(YYYY, Month D)` — at least one must fall inside the
  seven days before {friday.isoformat()};
- the closing attribution line, exactly:
  {ATTRIBUTION}

Leave the file uncommitted. Nothing is pushed and nothing is published; a person
reads it next and decides which Friday it runs.
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="report whether Friday's draft is due (and absent)")
    ap.add_argument("--prompt", action="store_true", help="print the writer's brief")
    ap.add_argument("--validate", metavar="FILE", help="validate a finished draft")
    ap.add_argument("--date", metavar="YYYY-MM-DD",
                    help="the Friday the draft is for (defaults to --today's Friday)")
    ap.add_argument("--today", metavar="YYYY-MM-DD",
                    help="treat this as the current date (tests, and a missed fire)")
    ap.add_argument("--figures", metavar="FILE",
                    help="the collector's output, for --prompt")
    ap.add_argument("--section", metavar="DIR",
                    help="the essays directory (default: the repo's), so a test "
                         "never reads the live corpus")
    args = ap.parse_args(argv)

    try:
        today = (dt.date.fromisoformat(args.today) if args.today
                 else dt.date.today())
    except ValueError:
        print(f"running-bill-draft: --today wants YYYY-MM-DD, got {args.today!r}",
              file=sys.stderr)
        return 2

    section = Path(args.section) if args.section else None

    if args.check:
        friday = next_friday(today)
        if friday is None:
            print(f"not due: {today.isoformat()} is a {today.strftime('%A')}, "
                  f"and the draft is written on the Thursday before")
            return 3
        path = target_path(friday, section)
        if path.exists():
            print(f"drafted: {friday.isoformat()} {path}")
            return 5
        print(f"due: {friday.isoformat()} {path}")
        return 0

    if args.date:
        try:
            friday = dt.date.fromisoformat(args.date)
        except ValueError:
            print(f"running-bill-draft: --date wants YYYY-MM-DD", file=sys.stderr)
            return 2
    else:
        friday = next_friday(today)
        if friday is None:
            print("running-bill-draft: --date is required outside Thursday/Friday",
                  file=sys.stderr)
            return 2

    if args.prompt:
        figures = Path(args.figures) if args.figures else None
        print(prompt(friday, figures, section))
        return 0

    if args.validate:
        try:
            problems = validate(Path(args.validate), friday)
        except Invalid as exc:
            print(f"running-bill-draft: {exc}", file=sys.stderr)
            return 4
        if problems:
            for problem in problems:
                print(f"running-bill-draft: {problem}", file=sys.stderr)
            return 4
        print(f"running-bill-draft: {args.validate} holds the shape")
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
