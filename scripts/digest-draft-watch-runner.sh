#!/bin/bash
# Stoic Saturday draft watchdog — invoked by launchd
# (com.huffmanwrites.digest-draft-watch) on Friday at 12:00 CT.
#
# WHY THIS JOB EXISTS. Since 28NOV26 publishing is the approval: a published
# letter's campaign is created by the Friday 21:00 sweep and, as the backstop, by
# `digest-release` at 05:53 on the send morning. That closes every failure except
# the first one — a letter that is never published at all. On 28NOV26 the letter
# was written Friday afternoon and published late in the evening, which is what
# makes a Friday-morning watch the useful one: it leaves the afternoon to write,
# and the 21:00 sweep still has something to schedule.
#
# Exit-code contract, mirroring sitrep-watchdog-runner.sh: a non-zero code from
# the checker routes to the shared alert, and the checker's own sentence is the
# alert's detail, so the banner says whether nothing is written or a draft is
# waiting in pending/ — different next steps.
set -euo pipefail

# launchd does not source the shell; export the full interactive PATH.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# Derived from this script's own location, never a path baked in here: in CI the
# checkout sits elsewhere and a hardcoded "/Users/<who>/..." names a missing file.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHECKER="$REPO/scripts/digest-draft-watch.py"
# Overridable so a test can exercise the alert routing without posting a banner.
LOG_DIR="${DIGEST_DRAFT_WATCH_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${DIGEST_DRAFT_WATCH_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/digest-draft-watch.out.log"
ERR_LOG="$LOG_DIR/digest-draft-watch.err.log"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }

echo "$(stamp): starting Stoic Saturday draft watch" >> "$OUT_LOG"

set +e
OUT="$(python3 "$CHECKER" "$@" 2>>"$ERR_LOG")"
RC=$?
set -e

printf '%s\n' "$OUT" >> "$OUT_LOG"
echo "$(stamp): finished (exit $RC)" >> "$OUT_LOG"

# No-op on success. `|| true` keeps a failing alert from masking the real code.
if [ "$RC" -ne 0 ]; then
  DETAIL="$(printf '%s\n' "$OUT" | tail -n 1)"
  DETAIL="${DETAIL#digest-draft-watch: }"
  if [ "${DIGEST_DRAFT_WATCH_DRY:-0}" = "1" ]; then
    echo "$(stamp): DRY RUN — would alert: $DETAIL" >> "$OUT_LOG"
  else
    "$ALERT" "digest-draft-watch" "$RC" "${DETAIL:-see $OUT_LOG}" || true
  fi
fi

exit "$RC"
