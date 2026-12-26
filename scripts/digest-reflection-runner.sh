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
# WHAT IT WRITES. The reflection, `pending/<Saturday>-reflection.md`, built from
# the week this site published. And, since 23DEC26, the letter's hero plate:
# two graded WebP files under static/img/articles/ plus
# `pending/<Saturday>-plate.txt`, the four hero fields the letter needs. Philip
# writes the letter on Friday morning; with the centre and the plate both made
# on Thursday, Friday is writing only. Nothing here publishes, commits or sends:
# pending/ is gitignored and the image files are untracked until the letter
# commits them.
#
# WHEN THE REFLECTION IS ALREADY THERE. The full run exits on "drafted", which
# left the plate unmade whenever a reflection had been written early — measured
# 24DEC26, when 2027-01-02's reflection was in place from 23DEC and the 31DEC
# fire would have exited before the image step, sending the plate into Friday
# morning. That case now asks the plate check first: a plate that passes exits 0
# and touches nothing, and a plate that is missing runs a plate-only brief
# against the reflection that exists. A plate missed to protect a file nobody
# asked to change would be the wrong trade in either direction.
#
# THE SUBJECT. A model cannot know what Philip is thinking about, so the brief
# points it at the week this site actually published — the SITREPs, the week's
# essays — and asks for one idea found there. That is a subject a reviewer can
# accept, reject or replace; it is not the reviewer's job done for them. The
# plate is drawn from that same idea, which is why it is made here and not on
# Friday from nothing.
#
# GATES. Shape (word floor, three paragraphs, an epigraph with a linked and dated
# attribution), the two prose rules, and `check-quotes.py --online` — because an
# epigraph whose wording cannot be linked is the one failure this file must never
# carry into the letter. A red gate leaves the draft in place and alerts. The
# plate is verified afterwards (`digest-assembly.py --verify-plate`) and a
# missing one raises a note rather than failing the run, because the reflection
# is the centre and it is intact either way.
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

TARGET="$(printf '%s\n' "$CHECK" | awk '{print $2}')"
REFLECTION="$(printf '%s\n' "$CHECK" | awk '{print $3}')"

PLATE_ONLY=0
case "$RC" in
  0) ;;
  3) exit 0 ;;
  5)
    # A reflection is already there, so the centre needs nothing. The plate may
    # still be missing — a person wrote the reflection early, or an earlier run
    # closed before its plate step — and Friday is meant to be writing only, so
    # the plate is made here from the reflection that exists. Both halves are
    # checked rather than assumed: 2027-01-02's reflection was written on 23DEC
    # and this run would otherwise have left the image to Friday.
    if python3 scripts/digest-assembly.py --verify-plate --date "$TARGET" >> "$OUT_LOG" 2>&1; then
      log "a reflection and its plate already exist for $TARGET; leaving both alone"
      exit 0
    fi
    log "a reflection already exists for $TARGET and its plate does not; making the plate only"
    PLATE_ONLY=1
    ;;
  *)
    log "the date check failed; see $ERR_LOG"
    "$ALERT" "$JOB" "$RC" "digest-reflection could not decide whether it is due; see $ERR_LOG" || true
    exit "$RC"
    ;;
esac

if [ "$PLATE_ONLY" = "1" ]; then
  log "making the plate for $TARGET; the reflection at $REFLECTION is left untouched"
else
  log "drafting the reflection for $TARGET at $REFLECTION"
fi

# The model is the dependency every AI job here has.
. "$REPO/scripts/ollama-probe.sh"
ollama_require "$JOB" "$OUT_LOG" || exit 1

if [ "$PLATE_ONLY" = "1" ]; then
  PROMPT="$(python3 scripts/digest-reflection.py --plate-prompt --date "$TARGET")"
else
  PROMPT="$(python3 scripts/digest-reflection.py --prompt --date "$TARGET")"
fi
if [ "${DIGEST_REFLECTION_SMOKE:-0}" = "1" ]; then
  PROMPT="Reply with exactly: SMOKE-OK"
fi

report_model_env
set +e
claude -p "$PROMPT" \
  -n "digest-reflection-$TARGET" \
  --permission-mode acceptEdits \
  --append-system-prompt "$WRITER_SAFETY_PROMPT" \
  --allowedTools "Read(./**),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(./pending/**),Edit(./pending/**),Write(./static/img/articles/**),Write(//tmp/**),Write(//var/folders/**),Glob(./**),Grep(./**),WebSearch,WebFetch,Bash(date *),Bash(mkdir *),Bash(python3 scripts/check-emdashes.py*),Bash(python3 scripts/check-prepositions.py*),Bash(python3 scripts/hero-image.py*),Bash(python3 scripts/grade-hero-navy.py*)" \
  >> "$OUT_LOG" 2>> "$ERR_LOG"
WRC=$?
set -e
log "writer finished (exit $WRC)"

if [ "${DIGEST_REFLECTION_SMOKE:-0}" = "1" ]; then
  log "SMOKE MODE — no reflection expected; exiting 0"
  exit 0
fi

if [ "$WRC" -ne 0 ]; then
  if [ "$PLATE_ONLY" = "1" ]; then
    log "the plate writer failed (exit $WRC); no plate was made"
    "$ALERT" "$JOB" 1 "the plate for the $TARGET letter could not be made. See $OUT_LOG" || true
  else
    log "the writer failed (exit $WRC)"
    "$ALERT" "$JOB" 1 "no reflection was written for the $TARGET letter. See $OUT_LOG" || true
  fi
  exit 1
fi

if [ "$PLATE_ONLY" != "1" ] && [ ! -f "$REFLECTION" ]; then
  log "the writer produced no reflection at $REFLECTION"
  "$ALERT" "$JOB" 1 "no reflection was written for the $TARGET letter. See $OUT_LOG" || true
  exit 1
fi

if [ "$PLATE_ONLY" != "1" ]; then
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
fi

# The plate is checked, not asserted. The reflection is the letter's centre and
# it is intact either way, so a missing plate raises a note and never fails this
# run: Friday can still make the image, and losing the centre to protect the
# ornament would be the wrong trade.
set +e
python3 scripts/digest-assembly.py --verify-plate --date "$TARGET" >> "$OUT_LOG" 2>&1
PLATE_RC=$?
set -e
log "plate: exit $PLATE_RC"
if [ "$PLATE_RC" -ne 0 ]; then
  "$ALERT" "$JOB" 0 "PLATE MISSING (not a failure) — the $TARGET reflection is ready, but its hero plate did not pass its check, so Friday has to make the image. See $OUT_LOG" note || true
fi

if [ "$PLATE_ONLY" = "1" ]; then
  if [ "$PLATE_RC" -eq 0 ]; then
    log "plate ready for $TARGET; the reflection was left untouched"
    "$ALERT" "$JOB" 0 "PLATE READY (not a failure) — the $TARGET reflection was already written, so its hero plate was the only outstanding piece; it is made and checked, and Friday is writing only." note || true
  else
    log "the plate-only run made no plate for $TARGET; Friday has to make the image"
  fi
  exit 0
fi

log "reflection ready: $REFLECTION (untracked, for review)"
"$ALERT" "$JOB" 0 "DRAFT READY (not a failure) — the $TARGET reflection is in pending/, every gate green. Friday's letter is assembled around it." note || true
exit 0
