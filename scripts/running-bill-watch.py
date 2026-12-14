#!/usr/bin/env python3
"""Watch for a Friday with no Running Bill installment.

The column is written by hand after Philip names the charge, so there is no
runner to fail: the only failure mode is a Friday that passes with nothing
published, and nothing else on this machine can see that absence. This job is
the counterpart of `sitrep-watchdog.py` for a weekly, hand-written series.

Exit codes: 0 the installment exists, or the check is not due yet; 1 missing or
still a draft; 3 the content root could not be read. Non-zero routes to
`scripts/alert-failure.sh` through `running-bill-watch-runner.sh`, and the state
file keeps one banner per date.

The check is about **the most recent Friday**, not about today. The plist fires
Fridays, but launchd runs a missed `StartCalendarInterval` on wake, and a
Saturday asking for Saturday's installment reported a file the series never
writes as missing (measured 14DEC26, on the job's first by-hand run).

Usage:
    python3 scripts/running-bill-watch.py
    python3 scripts/running-bill-watch.py --now 2026-12-18T07:30-06:00
    python3 scripts/running-bill-watch.py --now 2026-12-18T05:00-06:00
    python3 scripts/running-bill-watch.py --section /tmp/fixture --no-state
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
SECTION = REPO / "content" / "posts" / "essays"
SERIES = "running-bill"
STATE_FILE = Path.home() / "Library" / "Logs" / "running-bill-watch-state.json"
CT = ZoneInfo("America/Chicago")
FRIDAY = 4          # datetime.weekday(): Monday is 0, Sunday is 6


def ct_now(override: str | None) -> datetime:
    if override:
        stamp = datetime.fromisoformat(override)
        return stamp.astimezone(CT) if stamp.tzinfo else stamp.replace(tzinfo=CT)
    return datetime.now(CT)


def is_draft(path: Path) -> bool:
    """Read only the frontmatter, and treat an unparseable header as a problem."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return False
    head = text.split("---", 2)
    if len(head) < 3:
        return False
    m = re.search(r"^draft:\s*(\S+)\s*$", head[1], re.MULTILINE)
    return bool(m and m.group(1).strip().strip('"').lower() == "true")


def already_alerted(date_key: str, kind: str) -> bool:
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return f"{date_key}:{kind}" in state


def mark_alerted(date_key: str, kind: str) -> None:
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    state[f"{date_key}:{kind}"] = datetime.now(CT).isoformat(timespec="seconds")
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def most_recent_friday(now: datetime) -> "date":
    """The Friday this check is about: today's, or the one just passed.

    The plist fires on Fridays, but the check cannot assume it did. launchd runs
    a missed `StartCalendarInterval` on wake, so the run can land on a Saturday;
    asking for *today's* installment then reported a Saturday that will never
    exist as missing, and the banner would have told its reader to publish on a
    day the column does not publish. Measured 14DEC26, on the job's first
    by-hand run: a Monday asked for `running-bill-2026-12-14.md`, a file the
    series never writes, and called a correctly published Friday missing.

    The question the job actually asks is "did the last Friday publish?", and a
    late run should answer that rather than invent a new due date.
    """
    return (now - timedelta(days=(now.weekday() - FRIDAY) % 7)).date()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Alert when a Friday has no Running Bill.")
    ap.add_argument("--now", help="ISO timestamp to treat as the current time (CT assumed)")
    ap.add_argument("--section", help="content root holding running-bill-YYYY-MM-DD.md")
    ap.add_argument("--deadline", default="06:00", help="do not check before this CT time")
    ap.add_argument("--no-state", action="store_true", help="always report, never record")
    args = ap.parse_args(argv)

    now = ct_now(args.now)
    due = most_recent_friday(now)
    date_key = due.isoformat()
    section = Path(args.section) if args.section else SECTION

    hh, mm = (int(x) for x in args.deadline.split(":"))
    if now.time() < time(hh, mm):
        print(f"not due: {now:%Y-%m-%d %H:%M %Z} is before the {args.deadline} check")
        return 0

    if not section.is_dir():
        print(f"cannot read content root: {section}", file=sys.stderr)
        return 3

    target = section / f"{SERIES}-{date_key}.md"
    covered = len(list(section.glob(f"{SERIES}-*.md")))
    print(f"coverage: 1 date ({date_key}, the most recent Friday), "
          f"{covered} installment(s) in {section}")

    if not target.exists():
        if not args.no_state and already_alerted(date_key, "missing"):
            print(f"already alerted for {date_key}; no installment at {target.name}")
            return 0
        print(f"MISSING: no installment for {date_key} at {target}")
        if not args.no_state:
            mark_alerted(date_key, "missing")
        return 1

    if is_draft(target):
        if not args.no_state and already_alerted(date_key, "draft"):
            print(f"already alerted for {date_key}; {target.name} is still a draft")
            return 0
        print(f"DRAFT: {target.name} exists but is not published")
        if not args.no_state:
            mark_alerted(date_key, "draft")
        return 1

    print(f"OK: {target.name} is published")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
