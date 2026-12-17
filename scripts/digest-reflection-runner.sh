#!/bin/bash
# Stoic Saturday reflection runner — invoked by launchd
# (com.huffmanwrites.digest-reflection) on Thursday at 14:00 CT.
#
# WHY THIS JOB EXISTS. Philip, 14DEC26: "Schedule the reflection for Thursday
# afternoon." The letter is a Friday-afternoon task and the reflection is its
# centre; drafting the centre on Thursday leaves Friday to assemble a letter
# around something that already exists. Nothing here publishes, commits or sends:
# the file lands in pending/, which is gitignored, and a person rewrites it on
# Friday.
#
# THE SUBJECT. A model cannot know what Philip is thinking about, so the brief
# points it at the week this site actually published — the SITREPs, the week's
# essays — and asks for one idea found there. That is a subject a reviewer can
# accept, reject or replace; it is not the reviewer's job done for them.
#
# GATES. Shape (word floor, three paragraphs, an epigraph with a linked and dated
# attribution), the two prose rules, and `check-quotes.py --online` — because an
# epigraph whose wording cannot be linked is the one failure this file must never
# carry into the letter. A red gate leaves the draft in place and alerts.
#
# SMOKE: DIGEST_REFLECTION_SMOKE=1 replaces the brief with a one-line reply.
# DIGEST_REFLECTION_TODAY pins the clock for the date guard.
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$REPO/scripts/writer-safety.sh"
JOB="digest-reflection"
LOG_DIR="${DIGEST_REFLECTION_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${DIGEST_REFLECTION_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/digest-reflection.out.log"
ERR_LOG="$LOG_DIR/digest-reflection.err.log"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "$(stamp): $*" >> "$OUT_LOG"; }

cd "$REPO"

# The shared library resolves the model credentials the same way every AI job
# here does (keychain first, ~/.secrets second). Without it the session falls
# back to a dead OAuth token and dies with "OAuth session expired", which is
# what the first smoke run produced.
. "$REPO/scripts/publish-report.sh"

TODAY_ARGS=()
if [ -n "${DIGEST_REFLECTION_TODAY:-}" ]; then
  TODAY_ARGS=(--today "$DIGEST_REFLECTION_TODAY")
fi

log "starting Stoic Saturday reflection draft"

set +e
CHECK="$(python3 scripts/digest-reflection.py --check ${TODAY_ARGS[@]+"${TODAY_ARGS[@]}"} 2>>"$ERR_LOG")"
RC=$?
set -e
log "date check (exit $RC): $CHECK"
case "$RC" in
  0) ;;
  3) exit 0 ;;
  5)
    log "a reflection already exists for that Saturday; leaving it alone"
    exit 0
    ;;
  *)
    log "the date check failed; see $ERR_LOG"
    "$ALERT" "$JOB" "$RC" "digest-reflection could not decide whether it is due; see $ERR_LOG" || true
    exit "$RC"
    ;;
esac

TARGET="$(printf '%s\n' "$CHECK" | awk '{print $2}')"
REFLECTION="$(printf '%s\n' "$CHECK" | awk '{print $3}')"
log "drafting the reflection for $TARGET at $REFLECTION"

# The model is the dependency every AI job here has.
. "$REPO/scripts/ollama-probe.sh"
ollama_require "$JOB" "$OUT_LOG" || exit 1

PROMPT="$(python3 scripts/digest-reflection.py --prompt --date "$TARGET")"
if [ "${DIGEST_REFLECTION_SMOKE:-0}" = "1" ]; then
  PROMPT="Reply with exactly: SMOKE-OK"
fi

report_model_env
set +e
claude -p "$PROMPT" \
  -n "digest-reflection-$TARGET" \
  --permission-mode acceptEdits \
  --append-system-prompt "$WRITER_SAFETY_PROMPT" \
  --allowedTools "Read(./**),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(./pending/**),Edit(./pending/**),Write(//tmp/**),Write(//var/folders/**),Glob(./**),Grep(./**),WebSearch,WebFetch,Bash(date *),Bash(mkdir *),Bash(python3 scripts/check-emdashes.py*),Bash(python3 scripts/check-prepositions.py*)" \
  >> "$OUT_LOG" 2>> "$ERR_LOG"
WRC=$?
set -e
log "writer finished (exit $WRC)"

if [ "${DIGEST_REFLECTION_SMOKE:-0}" = "1" ]; then
  log "SMOKE MODE — no reflection expected; exiting 0"
  exit 0
fi

if [ "$WRC" -ne 0 ] || [ ! -f "$REFLECTION" ]; then
  log "the writer produced no reflection at $REFLECTION"
  "$ALERT" "$JOB" 1 "no reflection was written for the $TARGET letter. See $OUT_LOG" || true
  exit 1
fi

set +e
python3 scripts/digest-reflection.py --validate "$REFLECTION" --date "$TARGET" >> "$OUT_LOG" 2>&1
VRC=$?
python3 scripts/check-emdashes.py --file "$REFLECTION" >> "$OUT_LOG" 2>&1
DRC=$?
python3 scripts/check-prepositions.py --file "$REFLECTION" >> "$OUT_LOG" 2>&1
PRC=$?
python3 scripts/check-quotes.py --file "$REFLECTION" --online >> "$OUT_LOG" 2>&1
QRC=$?
set -e
log "gates: shape $VRC, em-dashes $DRC, prepositions $PRC, quotes(online) $QRC"

if [ "$VRC" -ne 0 ] || [ "$DRC" -ne 0 ] || [ "$PRC" -ne 0 ] || [ "$QRC" -ne 0 ]; then
  log "a gate failed; the draft stays in pending/ for repair and is not sent"
  "$ALERT" "$JOB" 1 "the $TARGET reflection failed a gate (shape $VRC, dashes $DRC, preps $PRC, quotes $QRC). It is in pending/, unsent. See $OUT_LOG" || true
  exit 1
fi

log "reflection ready: $REFLECTION (untracked, for review)"
"$ALERT" "$JOB" 1 "DRAFT READY (not a failure) — the $TARGET reflection is in pending/, every gate green. Friday's letter is assembled around it." || true
exit 0
