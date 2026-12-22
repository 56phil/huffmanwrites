#!/usr/bin/env python3
"""Watch the dated page /ahead/ for entries whose date has passed unamended.

WHY THIS EXISTS. `content/ahead/_index.md` is a page made entirely of claims that
expire: a FEMA answer due 31DEC26, an inauguration on 4JAN27, a writ, a filing
window, two hearings calendars, a primary and an election. Every one is a `##`
heading with a date and a link, and the page says "Last checked December 22,
2026". Nothing in this repo reads it again, so the first two entries go stale
inside a fortnight and the page goes on stating them as though they were still
coming. That is the same shape `essay-watch` exists for, one page larger.

WHAT "DEALT WITH" MEANS. A section whose date has passed must carry an amendment
a reader can see: a paragraph opening with a bold verb, one of

    **Answered ...   **Moved ...   **Dropped ...   **Postponed ...   **Cancelled ...

`essay-watch` renders its own note because its finding arrives as a headline and
a link. This one cannot: whether the FEMA deadline was met, and what the
delegation said, is a judgement that needs a fetched source, and an automated
editor's claim is only as true as its trigger (20NOV26, three published notes
asserting things that were false). So the checker reports and a person writes.

A HEADING IT CANNOT DATE IS A FINDING, not a note. The page's contract is that
every section is a date; a heading the parser cannot read would otherwise sit
there forever, checked by nothing, which is the blind-gate direction.

Exit codes, matching the vocabulary the shared alert reads: 0 every passed entry
is amended (or nothing has passed), 1 something needs a hand, 3 the page could
not be read or carries no dated section at all.

Usage:
    python3 scripts/ahead-watch.py
    python3 scripts/ahead-watch.py --now 2027-01-05
    python3 scripts/ahead-watch.py --file /tmp/ahead.md --json
"""

from __future__ import annotations

import argparse
import calendar
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_FILE = REPO / "content" / "ahead" / "_index.md"

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
}
MONTH_ALT = "|".join(MONTHS)

# A paragraph opening with one of these bold verbs is the amendment marker: the
# page has been dealt with for that section, and it says so where a reader sees it.
AMENDED = re.compile(r"^\*\*(Answered|Moved|Dropped|Postponed|Cancelled)\b", re.I)

EXACT = re.compile(rf"^({MONTH_ALT})\s+(\d{{1,2}}),\s*(\d{{4}})$", re.I)
MID = re.compile(rf"^Mid-({MONTH_ALT})\s+(\d{{4}})$", re.I)
RANGE = re.compile(rf"^({MONTH_ALT})\s+to\s+({MONTH_ALT})\s+(\d{{4}})$", re.I)
MONTH_ONLY = re.compile(rf"^({MONTH_ALT})\s+(\d{{4}})$", re.I)
SEASON = re.compile(r"^(Spring|Summer|Fall|Autumn|Winter)\s+(\d{4})$", re.I)

SEASONS = {  # season -> (start month, day, end month, day)
    "spring": (3, 20, 6, 20),
    "summer": (6, 21, 9, 21),
    "fall": (9, 22, 12, 20),
    "autumn": (9, 22, 12, 20),
}


def last_day(year: int, month: int) -> dt.date:
    return dt.date(year, month, calendar.monthrange(year, month)[1])


def parse_heading(text: str):
    """Return (start, end, kind) for a section heading, or None.

    `end` is the day after which the entry is due; a range uses the last day of
    its final month, so "February to June 2027" is not due on 1 March.
    """
    text = text.strip()
    m = EXACT.match(text)
    if m:
        d = dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        return d, d, "exact"
    m = MID.match(text)
    if m:
        year, month = int(m.group(2)), MONTHS[m.group(1).lower()]
        return dt.date(year, month, 10), dt.date(year, month, 20), "mid-month"
    m = RANGE.match(text)
    if m:
        y = int(m.group(3))
        a, b = MONTHS[m.group(1).lower()], MONTHS[m.group(2).lower()]
        start = dt.date(y, a, 1)
        end = last_day(y, b) if b >= a else last_day(y + 1, b)
        return start, end, "range"
    m = MONTH_ONLY.match(text)
    if m:
        y, mo = int(m.group(2)), MONTHS[m.group(1).lower()]
        return dt.date(y, mo, 1), last_day(y, mo), "month"
    m = SEASON.match(text)
    if m and m.group(1).lower() in SEASONS:
        y = int(m.group(2))
        sm, sd, em, ed = SEASONS[m.group(1).lower()]
        return dt.date(y, sm, sd), dt.date(y, em, ed), "season"
    return None


def sections(text: str):
    """Yield (heading, body) for each `## ` section after the front matter."""
    body = text
    if body.startswith("---"):
        parts = body.split("---", 2)
        if len(parts) == 3:
            body = parts[2]
    current, buf = None, []
    for line in body.splitlines():
        if line.startswith("## "):
            if current is not None:
                yield current, "\n".join(buf)
            current, buf = line[3:].strip(), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        yield current, "\n".join(buf)


def check(path: Path, now: dt.date):
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ahead-watch: cannot read {path}: {exc}", file=sys.stderr)
        return 3, {"coverage": 0, "findings": [], "ok": [], "undated": []}

    findings, ok, undated = [], [], []
    count = 0
    for heading, body in sections(text):
        parsed = parse_heading(heading)
        if parsed is None:
            undated.append(heading)
            continue
        count += 1
        start, end, kind = parsed
        amended = any(AMENDED.match(line.strip()) for line in body.splitlines())
        record = {
            "heading": heading,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "kind": kind,
            "amended": amended,
        }
        if now > end:
            if amended:
                ok.append(record)
            else:
                findings.append(record)
        else:
            ok.append(record)

    print(f"coverage: {count} dated section(s)")
    for r in findings:
        span = r["start"] if r["start"] == r["end"] else f'{r["start"]}..{r["end"]}'
        print(f'DUE and unamended — "{r["heading"]}" ({span}) passed on {r["end"]}; '
              f"amend the section or move the date")
    for h in undated:
        print(f'UNDATED — "{h}" carries no date this checker can read; the page '
              f"promises every section is a date")
    for r in ok:
        if r["end"] < now.isoformat():
            print(f'amended — "{r["heading"]}"')
    if count == 0:
        print("ahead-watch: the page carries no dated section at all, which means "
              "this checker is inspecting nothing", file=sys.stderr)
        return 3, {"coverage": 0, "findings": findings, "ok": ok, "undated": undated}
    if findings or undated:
        return 1, {"coverage": count, "findings": findings, "ok": ok, "undated": undated}
    print(f"ahead-watch: {count} dated section(s), nothing overdue")
    return 0, {"coverage": count, "findings": findings, "ok": ok, "undated": undated}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file", default=str(DEFAULT_FILE))
    ap.add_argument("--now", help="YYYY-MM-DD; defaults to $AHEAD_WATCH_TODAY, "
                                  "then to the system clock")
    ap.add_argument("--json", action="store_true", help="print the record as JSON")
    args = ap.parse_args(argv)

    stamp = args.now or os.environ.get("AHEAD_WATCH_TODAY") or None
    now = dt.date.fromisoformat(stamp) if stamp else dt.date.today()
    rc, record = check(Path(args.file), now)
    if args.json:
        record["now"] = now.isoformat()
        print(json.dumps(record, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
