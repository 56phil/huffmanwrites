#!/bin/bash
# Assemble the Stoic Saturday letter once, on Christmas morning.
# Invoked by launchd (com.huffmanwrites.digest-assembly-once) on 25 December at
# 07:15 CT, and it removes its own plist when it has finished.
#
# WHY A JOB OF ITS OWN. The 26DEC26 letter is released at 05:53 the next
# morning, and the Friday assembly would hand the person publishing it a draft
# at 15:30 the day it was already due to be read. Philip, 24DEC26: assemble it
# on Christmas morning so the day is reading rather than waiting. The regular
# Friday 15:30 assembly still fires and exits 0 on "a letter already exists", so
# a missed fire here costs a delay, not a letter.
#
# ONE-OFF. launchd has no Year key, so `Month 12 / Day 25` would fire every
# Christmas forever. The run therefore removes its own plist, and removes it
# BEFORE booting the job out: bootout ends the process that calls it, so a
# deletion placed after that call would never run.
#
# WHAT IT DOES NOT DO. Nothing here publishes, commits or sends. The draft lands
# in the gitignored pending/ and a person reads it, exactly as the Friday job's
# draft is read.
#
# OVERRIDES, all for the test suite. A runner whose side effect is deleting a
# file in ~/Library/LaunchAgents must not be exercised against the real one --
# that is the mistake TestInstallSecret made with the keychain, where a test
# wrote over a live item -- so the plist path, the launcher and the child are
# each injectable.
set -uo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LABEL="com.huffmanwrites.digest-assembly-once"
PLIST="${DIGEST_ASSEMBLY_ONCE_PLIST:-$HOME/Library/LaunchAgents/$LABEL.plist}"
LAUNCHCTL="${DIGEST_ASSEMBLY_ONCE_LAUNCHCTL:-launchctl}"
CHILD="${DIGEST_ASSEMBLY_ONCE_CHILD:-$REPO/scripts/digest-assembly-runner.sh}"
LOG_DIR="${DIGEST_ASSEMBLY_ONCE_LOG_DIR:-$HOME/Library/Logs}"
OUT_LOG="$LOG_DIR/digest-assembly-once.out.log"
ERR_LOG="$LOG_DIR/digest-assembly-once.err.log"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log()   { echo "$(stamp): $*" >> "$OUT_LOG"; }

cd "$REPO" || exit 1

log "starting the one-off Christmas assembly ($CHILD)"

set +e
/bin/bash "$CHILD" >>"$OUT_LOG" 2>>"$ERR_LOG"
RC=$?
set -e

log "assembly finished (exit $RC)"

# The plist goes first; see the bootout note in the header. Its absence is a
# fact worth logging rather than a failure, because a second run by hand (or a
# wake-time re-fire after the deletion) will find it already gone.
if [ -f "$PLIST" ]; then
  rm -f "$PLIST"
  log "removed $PLIST (one-off; this job fires once)"
else
  log "no plist at $PLIST; nothing to remove"
fi
"$LAUNCHCTL" bootout "gui/$(id -u)/$LABEL" >>"$OUT_LOG" 2>>"$ERR_LOG" || true

exit "$RC"
