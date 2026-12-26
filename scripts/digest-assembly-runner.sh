#!/bin/bash
# Stoic Saturday assembly runner — invoked by launchd
# (com.huffmanwrites.digest-assembly) on Friday at 15:30 CT.
#
# WHY THIS JOB EXISTS. Philip, 15DEC26: schedule Friday's assembly for 15:30.
# Thursday's job drafts the reflection, and until now the assembly was a hand
# task with nothing on the clock. It now has a time: the letter lands in
# pending/ with three hours before the 21:00 sweep schedules its campaign and
# well before the 18:00 draft watch asks whether a letter exists.
#
# WHAT IT WRITES. One draft, pending/<Saturday>.md, built around the reflection
# file Thursday produced. The reflection is copied verbatim; the week's items,
# the reports roundup, the Practice, the sources and the plate are the
# assembly's work. Nothing here publishes, commits or sends — pending/ is
# gitignored and a person reads the letter before it goes anywhere.
#
# GATES. The letter's shape (frontmatter, sections, the 05:53 stamp, a hero that
# names a real file, the attribution), both prose rules, the online quotation
# check, the online link check that compares each cited page's own title, and the
# hero-path check. A red gate leaves the draft in place and alerts.
#
# SMOKE: DIGEST_ASSEMBLY_SMOKE=1 replaces the brief with a one-line reply.
# DIGEST_ASSEMBLY_TODAY pins the clock for the date guard.
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$REPO/scripts/writer-safety.sh"
JOB="digest-assembly"
LOG_DIR="${DIGEST_ASSEMBLY_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${DIGEST_ASSEMBLY_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/digest-assembly.out.log"
ERR_LOG="$LOG_DIR/digest-assembly.err.log"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "$(stamp): $*" >> "$OUT_LOG"; }

cd "$REPO"

# The shared library resolves the model credentials every AI job here uses.
. "$REPO/scripts/publish-report.sh"

TODAY_ARGS=()
if [ -n "${DIGEST_ASSEMBLY_TODAY:-}" ]; then
  TODAY_ARGS=(--today "$DIGEST_ASSEMBLY_TODAY")
fi

log "starting Stoic Saturday assembly"

set +e
CHECK="$(python3 scripts/digest-assembly.py --check ${TODAY_ARGS[@]+"${TODAY_ARGS[@]}"} 2>>"$ERR_LOG")"
RC=$?
set -e
log "date check (exit $RC): $CHECK"
case "$RC" in
  0) ;;
  3) log "not due; exiting"; exit 0 ;;
  5) log "a letter already exists for that Saturday; leaving it alone"; exit 0 ;;
  4)
    log "no reflection to assemble around; the Thursday job did not produce one"
    "$ALERT" "$JOB" 1 "FAILED — no reflection in pending/ for this Saturday, so the letter could not be assembled. Run scripts/digest-reflection-runner.sh by hand." || true
    exit 1
    ;;
  *) log "date check failed (exit $RC)"; exit "$RC" ;;
esac

TARGET="$(printf '%s\n' "$CHECK" | awk '{print $2}')"
LETTER="$(printf '%s\n' "$CHECK" | awk '{print $3}')"
REFLECTION="$(printf '%s\n' "$CHECK" | awk '{print $4}')"
log "assembling the letter for $TARGET at $LETTER around $REFLECTION"

# The model is the dependency every AI job here has.
. "$REPO/scripts/ollama-probe.sh"
ollama_require "$JOB" "$OUT_LOG" || exit 1

PROMPT="$(python3 scripts/digest-assembly.py --prompt --date "$TARGET")"
if [ "${DIGEST_ASSEMBLY_SMOKE:-0}" = "1" ]; then
  PROMPT="Reply with exactly: SMOKE-OK"
fi

report_model_env
WRITER_OUT="$(mktemp)"
trap 'rm -f "$WRITER_OUT"' EXIT
set +e
claude -p "$PROMPT" \
  -n "digest-assembly-$TARGET" \
  --permission-mode acceptEdits \
  --append-system-prompt "$WRITER_SAFETY_PROMPT" \
  --allowedTools "Read(./**),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(./pending/**),Edit(./pending/**),Write(//tmp/**),Write(//var/folders/**),Glob(./**),Grep(./**),WebSearch,WebFetch,Bash(date *),Bash(mkdir *),Bash(python3 scripts/check-emdashes.py*),Bash(python3 scripts/check-prepositions.py*),Bash(python3 scripts/hero-image.py*),Bash(python3 scripts/grade-hero-navy.py*)" \
  2>> "$ERR_LOG" | tee -a "$OUT_LOG" > "$WRITER_OUT"
WRC=$?
set -e
log "writer finished (exit $WRC)"

if [ "${DIGEST_ASSEMBLY_SMOKE:-0}" = "1" ]; then
  # A smoke that exits 0 whether or not the writer answered would prove nothing;
  # the running-bill smoke passed while the writer was failing to authenticate.
  if [ "$WRC" -ne 0 ] || ! grep -q "SMOKE-OK" "$WRITER_OUT"; then
    log "FAILED: the smoke writer exited $WRC without answering SMOKE-OK"
    "$ALERT" "$JOB" 1 "FAILED (smoke) — the assembly writer exited $WRC without answering SMOKE-OK." || true
    exit 1
  fi
  log "smoke run complete"
  exit 0
fi

if [ "$WRC" -ne 0 ] || [ ! -f "$LETTER" ]; then
  log "FAILED: the writer exited $WRC and $LETTER is $([ -f "$LETTER" ] && echo present || echo missing)"
  "$ALERT" "$JOB" 1 "FAILED — the assembly for $TARGET did not produce $LETTER (writer exit $WRC)." || true
  exit 1
fi

set +e
python3 scripts/digest-assembly.py --validate "$LETTER" --date "$TARGET" >> "$OUT_LOG" 2>&1
VRC=$?
python3 scripts/check-emdashes.py --file "$LETTER" >> "$OUT_LOG" 2>&1
DRC=$?
python3 scripts/check-prepositions.py --file "$LETTER" >> "$OUT_LOG" 2>&1
PRC=$?
python3 scripts/check-quotes.py --file "$LETTER" --online >> "$OUT_LOG" 2>&1
QRC=$?
python3 scripts/check-links.py --file "$LETTER" --online --titles >> "$OUT_LOG" 2>&1
LRC=$?
python3 scripts/check-hero-paths.py >> "$OUT_LOG" 2>&1
HRC=$?
set -e
log "gates: shape $VRC, em-dashes $DRC, prepositions $PRC, quotes(online) $QRC, links(online) $LRC, hero paths $HRC"

if [ "$VRC" -ne 0 ] || [ "$DRC" -ne 0 ] || [ "$PRC" -ne 0 ] || [ "$QRC" -ne 0 ] || [ "$LRC" -ne 0 ] || [ "$HRC" -ne 0 ]; then
  log "FAILED: a gate is red; the draft is left in place for inspection"
  "$ALERT" "$JOB" 1 "FAILED — the $TARGET letter is in pending/ but a gate is red (shape $VRC, em-dashes $DRC, prepositions $PRC, quotes $QRC, links $LRC, heroes $HRC). Read $OUT_LOG." || true
  exit 1
fi

log "letter ready: $LETTER (untracked, for review)"
"$ALERT" "$JOB" 0 "DRAFT READY (not a failure) — the $TARGET letter is in pending/, every gate green. Read it, edit it, then publish; the send follows automatically." note || true
exit 0
