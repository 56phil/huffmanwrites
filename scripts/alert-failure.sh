#!/bin/bash
# Shared failure alert for the huffmanwrites scheduled jobs.
#
# Usage: alert-failure.sh <job-name> <exit-code> [detail] [failure|note]
#
# These jobs run unattended under launchd. Before this existed a failure left
# nothing but a log line: on 2026-09-06 the Senate job exited 127 and then 1,
# and the first real ninety-days run would have failed the same way — silently.
#
# Two channels on purpose. The durable record always lands, even if the machine
# is asleep, the GUI session is absent, or Notification Center drops the banner.
# The notification is the part that actually gets noticed.
#
# Contract: never changes the caller's exit status, never fails, and is a no-op
# on success — except for `note`, which is an alert about an event that is not a
# fault and therefore passes exit code 0.
#
# WHY A SECOND KIND. Until 25DEC26 the Stoic Saturday draft-ready path passed
# exit 1 to this script, so every Friday the record read "FAILED digest-assembly
# (exit 1) — DRAFT READY (not a failure)" and the desktop banner said
# "huffmanwrites job failed" with a Basso sound, over a letter whose every gate
# was green. A banner that cries failure for a success is the same defect the
# watchers avoid by opening their detail with "FINDING (not a failure)", and it
# is worse here because the event is the job doing exactly what it was built to
# do. A `note` writes "NOTE <job> — ..." with no exit code in the line, and
# posts with a neutral title and a different sound.
set +e

JOB="${1:-unknown}"
RC="${2:-1}"
DETAIL="${3:-}"
KIND="${4:-failure}"

# Both paths are overridable for one reason: a test that reaches the real
# notification posts a banner nobody can dismiss, and the rule this script's
# callers are held to (a test must never raise a live alert) applies to the
# script itself.
ALERT_LOG="${ALERT_LOG:-$HOME/Library/Logs/huffmanwrites-alerts.log}"
# The directory is created before the redirect rather than trusted to exist: a
# `printf >> path` with no parent prints an error to the caller's stderr log and
# leaves nothing recorded, which is the silence this script exists to prevent.
mkdir -p "$(dirname "$ALERT_LOG")" 2>/dev/null
OSASCRIPT="${ALERT_OSASCRIPT:-/usr/bin/osascript}"
STAMP="$(date '+%Y-%m-%d %H:%M:%S %Z')"

# Success is not a failure alert, so callers can invoke this unconditionally
# with whatever code they ended up with. A note is the exception: it is asked
# for by name, so it fires on exit 0.
#
# Validate RC before comparing: a non-numeric value would make `[ "$RC" -eq 0 ]`
# print "integer expression expected" to the caller's stderr log and then
# evaluate false, raising a spurious alert. Anything unparseable is treated as a
# failure, which is the safe direction — an alert on a bad code beats silence.
NUMERIC=1
case "$RC" in
  ''|*[!0-9]*) NUMERIC=0 ;;
esac
if [ "$KIND" != "note" ] && [ "$NUMERIC" = 1 ] && [ "$RC" -eq 0 ]; then
  exit 0
fi

if [ "$KIND" = "note" ]; then
  TITLE="huffmanwrites"
  SOUND="Glass"
  LINE="$STAMP: NOTE $JOB"
else
  TITLE="huffmanwrites job failed"
  SOUND="Basso"
  LINE="$STAMP: FAILED $JOB (exit $RC)"
fi
[ -n "$DETAIL" ] && LINE="$LINE — $DETAIL"

# 1. Durable record. Written before the notification so a crash in osascript
#    still leaves evidence on disk.
printf '%s\n' "$LINE" >> "$ALERT_LOG" 2>/dev/null

# 2. Notification Center banner. LaunchAgents run inside the user's GUI session,
#    so this reaches the desktop. Every field is passed as an argument rather
#    than interpolated into the AppleScript source, which keeps quotes and
#    backslashes in the log line from breaking the script.
"$OSASCRIPT" \
  -e 'on run argv' \
  -e 'display notification (item 1 of argv) with title (item 2 of argv) subtitle (item 3 of argv) sound name (item 4 of argv)' \
  -e 'end run' \
  "$LINE" "$TITLE" "$JOB" "$SOUND" >/dev/null 2>&1

exit 0
