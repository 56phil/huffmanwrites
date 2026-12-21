#!/bin/bash
# Did com.huffmanwrites.wiki-check's 13:30 Monday fire actually run?
#
# Installed as a ONE-OFF for 21DEC26 and uninstalled after its single firing.
# The reason it exists: on 21DEC26 the wiki-check agent was found to have logged
# nothing since 07DEC26, so the 14DEC26 Monday slot had passed in silence with
# the plist valid, the installed copy identical to the repo copy, and every
# gate green. The registration was reloaded and kickstarted by hand, which
# proves launchd can start it but not that the calendar trigger survives. This
# asks launchd that second question 6 minutes after the slot and alerts when the
# answer is no.
#
# Exit 0 when the fire is in the log, 3 when it is not (and an alert is raised),
# 0 on any date but the one it was installed for, because launchd has no Year
# key and would otherwise fire every 21 December for ever.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Injected by tests and by any rehearsal: nothing here reads the clock twice.
NOW="${WIKI_CHECK_VERIFY_NOW:-$(date '+%Y-%m-%d %H:%M:%S')}"
TODAY="${NOW%% *}"
TARGET_LOG="${WIKI_CHECK_VERIFY_LOG:-$HOME/Library/Logs/wiki-check.out.log}"
# A test that runs this runner must reach a stub, never the desktop banner.
ALERT="${WIKI_CHECK_VERIFY_ALERT:-$REPO/scripts/alert-failure.sh}"
# The slot being verified: Monday 13:30 CT. The job needs a few seconds to write
# its first line, so the window opens at 13:30:00 rather than at a later minute.
SLOT="13:30:00"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }

# One-off: only the date it was installed for. Exit 0 and say why, because a
# non-zero exit every 21 December is an alert that trains its reader to ignore
# alerts.
if [ "$TODAY" != "2026-12-21" ]; then
  echo "$(stamp): not due — installed for 2026-12-21, this is $TODAY"
  exit 0
fi

PY="$("$REPO/scripts/pinned-python.sh")" || PY=python3

echo "$(stamp): verifying that wiki-check logged a run at or after $TODAY $SLOT"
set +e
VERDICT="$("$PY" "$REPO/scripts/check-job-fired.py" --log "$TARGET_LOG" --since "$TODAY $SLOT" 2>&1)"
RC=$?
set -e
echo "$VERDICT"

if [ "$RC" -eq 0 ]; then
  echo "$(stamp): the 13:30 fire ran — the reload holds"
  exit 0
fi

echo "$(stamp): the 13:30 fire did not run (checker exit $RC)"
"$ALERT" "wiki-check" 3 "no run logged after $TODAY $SLOT; the 14DEC26 silence has repeated and the calendar trigger needs more than a bootstrap — see $TARGET_LOG" || true
exit 3
