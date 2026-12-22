#!/bin/bash
# /ahead/ watcher runner — invoked by launchd (com.huffmanwrites.ahead-watch)
# on Monday at 09:45 CT.
#
# WHY THIS JOB EXISTS. `content/ahead/_index.md` is a page of dated claims: a
# FEMA answer due 31DEC26, an inauguration on 4JAN27, a writ, a filing window, a
# hearings calendar, a primary and an election. The page states them as coming,
# and nothing in this repo reads it again. The first two expire inside a
# fortnight of publication, and the page goes on asserting them as though they
# were still ahead. `essay-watch` exists so a published claim that expires is
# amended rather than merely flagged; this is the same shape, one page larger.
#
# A FINDING IS NOT A FAILURE, and the alert says so. The shared channel
# (scripts/alert-failure.sh) is used because a second notification path is how an
# alert gets missed — but the detail line opens with "FINDING (not a failure)",
# so a banner that means "read this, then amend the page" never reads as "the
# site broke". Exit 3 (the page could not be read, or carries no dated section)
# is a real failure and alerts without that prefix.
#
# The amendment is a person's, not this job's. Whether the FEMA deadline was met
# needs a fetched source and a judgement, and an automated editor's claim is only
# as true as its trigger (20NOV26: three published notes asserting things that
# were false). The checker reports the overdue headings; the human writes
# **Answered / **Moved / **Dropped into the section, which is what the next run
# reads as "dealt with".
#
# AHEAD_WATCH_DRY=1 prints what it would alert instead of raising a banner, and
# AHEAD_WATCH_NOW=YYYY-MM-DD pins the clock, so both the finding path and the
# quiet path are provable without waiting for a month.
set -euo pipefail

# launchd does not source the shell; export the full interactive PATH.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHECKER="$REPO/scripts/ahead-watch.py"
LOG_DIR="${AHEAD_WATCH_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${AHEAD_WATCH_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/ahead-watch.out.log"
ERR_LOG="$LOG_DIR/ahead-watch.err.log"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }

# The clock is injectable so both the finding path and the quiet path are
# provable without waiting for a month. AHEAD_WATCH_NOW is the old spelling and
# still works.
CLOCK="${AHEAD_WATCH_TODAY:-${AHEAD_WATCH_NOW:-}}"
ARGS=()
if [ -n "$CLOCK" ]; then
  ARGS+=(--now "$CLOCK")
fi

echo "$(stamp): starting /ahead/ watch" >> "$OUT_LOG"

set +e
OUT="$(python3 "$CHECKER" "${ARGS[@]+"${ARGS[@]}"}" 2>>"$ERR_LOG")"
RC=$?
set -e

printf '%s\n' "$OUT" >> "$OUT_LOG"
echo "$(stamp): finished (exit $RC)" >> "$OUT_LOG"

case "$RC" in
  0) exit 0 ;;
esac

# The first real finding, never the coverage line that precedes it.
DETAIL="$(printf '%s\n' "$OUT" | grep -m1 -E 'DUE and unamended|UNDATED' || true)"
DETAIL="${DETAIL:-$(printf '%s\n' "$OUT" | grep -m1 'coverage' || true)}"
DETAIL="${DETAIL:-the /ahead/ page could not be checked}"
if [ "$RC" -eq 1 ]; then
  FINDING="$(printf '%s\n' "$OUT" | grep -c -E 'DUE and unamended|UNDATED' || true)"
  DETAIL="FINDING (not a failure) — $FINDING item(s) need a hand: $DETAIL"
fi
if [ "${AHEAD_WATCH_DRY:-0}" = "1" ]; then
  echo "$(stamp): DRY RUN, would alert: $DETAIL" >> "$OUT_LOG"
else
  "$ALERT" "ahead-watch" "$RC" "${DETAIL:-see $OUT_LOG}" || true
fi

exit "$RC"
