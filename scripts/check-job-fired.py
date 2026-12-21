#!/usr/bin/env python3
"""Report whether a launchd job's log carries a line dated at or after a time.

WHY THIS EXISTS. A job that fails raises an alert; a job that never fires
raises nothing, because every alert in this repo is written from inside a run.
Measured 21DEC26: `com.huffmanwrites.wiki-check` logged nothing after 07DEC26
13:33, the 14DEC26 Monday slot passed with every banner green, and the vault
went two weeks without an audit. The registration was stale; the absence was
invisible. This reads a log for a timestamped line and says which of the two it
found, so a missed fire can be named in one command instead of an afternoon.

WHAT COUNTS AS EVIDENCE. A line whose leading stamp parses as
`YYYY-MM-DD HH:MM:SS`. Both the runners' `stamp()` and the publishing tail write
that shape; a log with no such line is a job that wrote nothing, which is
reported as `not fired` rather than as a quiet success.

Exit codes, deliberately different claims:

  0  fired      a line at or after --since
  3  not fired  the log was read and holds nothing that recent
  2  no verdict the log is missing or unreadable (a claim about the checker)

Usage:
    check-job-fired.py --log ~/Library/Logs/wiki-check.out.log \\
                       --since '2026-12-21 13:30:00'
"""

import argparse
import os
import re
import sys

STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")


def stamps(path):
    """Every leading timestamp in the log, in file order."""
    found = []
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            match = STAMP.match(line)
            if match:
                found.append(match.group(1))
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--log", required=True, help="log file to read")
    parser.add_argument(
        "--since",
        required=True,
        help="local time as 'YYYY-MM-DD HH:MM:SS'; a line at or after this is a fire",
    )
    args = parser.parse_args(argv)

    if not os.path.isfile(args.log):
        print("no verdict: %s does not exist" % args.log)
        print("coverage: 0 logs")
        return 2

    try:
        found = stamps(args.log)
    except OSError as exc:
        print("no verdict: %s could not be read (%s)" % (args.log, exc))
        print("coverage: 0 logs")
        return 2

    recent = [stamp for stamp in found if stamp >= args.since]
    name = os.path.basename(args.log)

    if recent:
        print(
            "fired: %s carries %d line(s) at or after %s; the first is %s"
            % (name, len(recent), args.since, recent[0])
        )
        verdict = 0
    else:
        newest = ("the newest is %s" % found[-1]) if found else "it has none"
        print(
            "not fired: %s carries no line at or after %s; %s"
            % (name, args.since, newest)
        )
        verdict = 3

    # A collapsing count is the blind-gate failure: a job whose log format
    # changed would read as "not fired" for ever, so the number inspected is
    # printed whether the verdict is green or red.
    print("coverage: %d timestamped lines in %s" % (len(found), name))
    return verdict


if __name__ == "__main__":
    sys.exit(main())
