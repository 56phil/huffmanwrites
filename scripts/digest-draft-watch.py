#!/usr/bin/env python3
"""Alert when the coming Saturday has no published Stoic Saturday letter.

Why this exists. 28NOV26: the letter was written Friday afternoon, published,
and held for a review that never reached the send — no inbox, no alert, and the
page live since 05:53. Philip's answer is the standing rule now: "If something
is good enough to publish, it's good enough to send." So a published letter
sends itself (see `digest-campaign.py --schedule --next`, run by the Friday
21:00 sweep and by `digest-release`), and the only remaining way to lose an
edition is for the letter never to be published at all.

Nothing watched for that. `weekly-integrity`'s Friday fire schedules what exists
and says nothing when nothing does — correctly, because on a Monday there is
nothing yet. This checker is the Friday-evening half of that pair: it names the
coming Saturday and says whether a letter for it is published, so a letter still
unwritten at six can be written that evening and the 21:00 sweep then has
something to schedule.

    digest-draft-watch.py
    digest-draft-watch.py --now 2026-12-04T18:00:00-06:00 --section <dir>

Exit 0 when a letter dated the coming Saturday is published; 1 when none is.
The clock, the content root and the pending directory are all overridable for
one reason: a check whose answer depends on today's date and on what happens to
be in `content/` can be observed but not asserted about, and this repo has paid
for that lesson already (`scripts/sitrep-watchdog.py` carries the record).

A draft in `pending/` for the same Saturday is named in the message, because
"written but not published" and "not written" need different next steps.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
SECTION = REPO / "content" / "posts" / "digests"
PENDING = REPO / "pending"
CT = ZoneInfo("America/Chicago")
SATURDAY = 5  # datetime.weekday(): Monday is 0


def _campaign_module():
    """`digest-campaign.py` itself, so "is this letter published" has one definition."""
    spec = importlib.util.spec_from_file_location(
        "digest_campaign", REPO / "scripts" / "digest-campaign.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def coming_saturday(now: dt.datetime) -> dt.date:
    """The next Saturday in Central time, counting today."""
    today = now.astimezone(CT).date() if now.tzinfo else now.date()
    return today + dt.timedelta(days=(SATURDAY - today.weekday()) % 7)


def is_due(now: dt.datetime) -> bool:
    """Whether a check at `now` is one the schedule asked for.

    The plist fires Friday 18:00 and also at load, because launchd runs a missed
    calendar event on wake but not at boot: a machine off or rebooting at six
    would otherwise skip the week silently. At load, only a Friday after the
    deadline is due — a Tuesday login must not raise a banner about a letter
    that is not yet wanted.

    The deadline was Friday 12:00 until 09DEC26. Philip: "Noon is too early.
    The newsletter is a Friday afternoon task. Move that check to 1800." The
    writing window is the afternoon, so the check that asks whether the window
    produced anything belongs at its end.
    """
    local = now.astimezone(CT) if now.tzinfo else now.replace(tzinfo=CT)
    return local.weekday() == SATURDAY - 1 and local.time() >= dt.time(18, 0)


def pending_draft(day: dt.date, pending: Path) -> "Path | None":
    """A draft in `pending/` stamped to this Saturday, if one is waiting."""
    if not pending.is_dir():
        return None
    for path in sorted(pending.glob("*.md")):
        if path.name in ("TEMPLATE.md",) or path.name.startswith("_"):
            continue
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        if f"date: {day.isoformat()}T" in text:
            return path
    return None


def main(argv: "list[str] | None" = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--now", help="ISO datetime to treat as the wall clock (default: now)")
    ap.add_argument("--section", help="published-letters directory (tests use a fixture)")
    ap.add_argument("--pending", help="draft directory (tests use a fixture)")
    args = ap.parse_args(argv)

    now = dt.datetime.fromisoformat(args.now) if args.now else dt.datetime.now(CT)
    if now.tzinfo is None:
        now = now.replace(tzinfo=CT)
    section = Path(args.section) if args.section else SECTION
    pending = Path(args.pending) if args.pending else PENDING
    day = coming_saturday(now)

    if not is_due(now):
        print(f"digest-draft-watch: not due — Friday 18:00 CT is the deadline for {day}")
        return 0

    published = _campaign_module().letter_for(day.isoformat(), section)
    if published is not None:
        print(f"digest-draft-watch: {published.name} is published for {day}")
        return 0

    draft = pending_draft(day, pending)
    if draft is not None:
        print(f"digest-draft-watch: no letter dated {day} is published; "
              f"{draft.name} is written and waiting in pending/ — publish it before "
              f"Friday's 21:00 sweep so its campaign is scheduled")
    else:
        print(f"digest-draft-watch: no letter dated {day} is published and none is "
              f"drafted — write and publish it before Friday's 21:00 sweep")
    return 1


if __name__ == "__main__":
    sys.exit(main())
