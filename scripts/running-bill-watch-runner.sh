#!/bin/bash
# The Running Bill watchdog — invoked by launchd
# (com.huffmanwrites.running-bill-watch) on Friday at 07:30 CT.
#
# WHY THIS JOB EXISTS. The column is written by hand after Philip names the
# charge, so there is no runner that can fail and no log that can show a missed
# week. A Friday that passes with nothing published is the only failure, and it
# is invisible to every other check: the site serves yesterday's front page, the
# build is green, and the alert path is never reached because nothing ran.
#
# Exit-code contract, mirroring digest-draft-watch-runner.sh: a non-zero code
# from the checker routes to the shared alert with the checker's own sentence as
# the detail, so the banner says whether the week has no file or has one still
# marked draft — different next steps.
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHECKER="$REPO/scripts/running-bill-watch.py"
LOG_DIR="${RUNNING_BILL_WATCH_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${RUNNING_BILL_WATCH_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/running-bill-watch.out.log"
ERR_LOG="$LOG_DIR/running-bill-watch.err.log"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }

echo "$(stamp): starting Running Bill watch" >> "$OUT_LOG"

set +e
OUT="$(python3 "$CHECKER" "$@" 2>>"$ERR_LOG")"
RC=$?
set -e

printf '%s\n' "$OUT" >> "$OUT_LOG"
echo "$(stamp): finished (exit $RC)" >> "$OUT_LOG"

if [ "$RC" -ne 0 ]; then
  DETAIL="$(printf '%s\n' "$OUT" | tail -n 1)"
  if [ "${RUNNING_BILL_WATCH_DRY:-0}" = "1" ]; then
    echo "$(stamp): DRY RUN — would alert: $DETAIL" >> "$OUT_LOG"
  else
    "$ALERT" "running-bill-watch" "$RC" "${DETAIL:-see $OUT_LOG}" || true
  fi
fi

exit "$RC"
