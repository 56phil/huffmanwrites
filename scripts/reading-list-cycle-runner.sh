#!/bin/bash
# Reading-list cycle runner — invoked by launchd (com.huffmanwrites.reading-list-cycle)
# on the last day of every month at 23:50 CT.
#
# WHY THIS JOB EXISTS. The reading list rotates monthly and the rule is that a
# month's concept is chosen at the end of the month before (see
# `content/reading-list/_index.md`). That is a decision with a date attached, which is
# the kind that gets forgotten: the page would simply keep saying "December
# 2026 · Gratitude" into February, the build would stay green, and nothing else
# in the repo would notice. The checker in `check-reading-list.py` prints a
# reminder when the cycle is a past month, but a reminder in a weekly log is not
# a decision; this job makes it.
#
# WHAT IT DECIDES, AND WITH WHAT. The writer is `claude -p` on the local model,
# given the pool of summarized books and told to read the summaries it picks.
# The runner owns everything after the prose: it validates the candidate against
# the builder's own rules, applies it, runs both prose checkers on the
# reflection and notes, rebuilds the artifacts, runs the reading-list gate and a
# production build, then commits, pushes, and waits for the PDF to answer at its
# public URL. A cycle the writer could not have validated is never taken on its
# word.
#
# A SUCCESS IS A NOTICE, NOT A FAILURE, and the detail line says so — the same
# contract as nord-stream-watch. The banner is how Philip learns which concept
# the month now carries without opening the page; exit 0 keeps the job itself
# out of the failure column.
#
# DRY RUN: READING_LIST_CYCLE_DRY=1 stops before the commit and prints what it
# would have published. READING_LIST_CYCLE_TODAY=YYYY-MM-DD overrides the
# clock, so the date guard is provable without waiting for the 31st.
set -euo pipefail

# /Library/TeX/texbin is required, not optional: the reading-list PDF is built by
# pandoc with the xelatex engine, and launchd does not inherit the shell PATH
# that finds it. Measured 14DEC26 on the first smoke run — the build failed with
# "'xelatex' not found" and the cycle was reverted.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/Library/TeX/texbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$REPO/scripts/writer-safety.sh"
JOB="reading-list-cycle"
LOG_DIR="${READING_LIST_CYCLE_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${READING_LIST_CYCLE_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/reading-list-cycle.out.log"
ERR_LOG="$LOG_DIR/reading-list-cycle.err.log"
mkdir -p "$LOG_DIR"

# Provider routing: Claude Code appends /v1/messages to ANTHROPIC_BASE_URL, so
# the base URL must NOT carry a /v1 suffix. Policy (Philip, 2026-09-06): no
# Anthropic or OpenAI resources. Auth uses the OLLAMA_API_KEY from the login
# keychain (huffmanwrites-ollama), with ~/.secrets as fallback — without it
# claude falls back to an OAuth session that is not there and the writer dies
# with "OAuth session expired".
OLLAMA_KEY="$(security find-generic-password -a "$USER" -s huffmanwrites-ollama -w 2>/dev/null)"
[ -z "$OLLAMA_KEY" ] && OLLAMA_KEY="$(grep -oE 'OLLAMA_API_KEY="[^"]+"' "$HOME/.secrets" 2>/dev/null | head -1 | cut -d'"' -f2)"
export ANTHROPIC_API_KEY="${OLLAMA_KEY:-}"
export ANTHROPIC_BASE_URL="http://localhost:11434"
export ANTHROPIC_MODEL="deepseek-v4.1-flash:cloud"
export CLAUDE_CODE_MAX_CONTEXT_TOKENS=1048576

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "$(stamp): $*" >> "$OUT_LOG"; }

cd "$REPO"

TODAY_ARGS=()
if [ -n "${READING_LIST_CYCLE_TODAY:-}" ]; then
  TODAY_ARGS=(--today "$READING_LIST_CYCLE_TODAY")
fi

log "starting reading-list cycle"

# --- The date guard. Exit 0 when it is not the end of the month: a job that
# --- alerts on every non-run trains its reader to ignore the alert.
set +e
DUE_OUT="$(python3 scripts/reading-list-cycle.py --check ${TODAY_ARGS[@]+"${TODAY_ARGS[@]}"} 2>>"$ERR_LOG")"
RC=$?
set -e
log "date check (exit $RC): $DUE_OUT"
if [ "$RC" -eq 3 ]; then
  exit 0
fi
if [ "$RC" -ne 0 ]; then
  "$ALERT" "$JOB" "$RC" "date check failed; see $ERR_LOG" || true
  exit "$RC"
fi
TARGET="$(printf '%s\n' "$DUE_OUT" | awk '{print $2}')"
log "deciding the $TARGET cycle"

# --- A month can be decided early. `next` in data/reading_list_source.json is a
# --- complete cycle for the following month; when the job falls due for that
# --- month it publishes that instead of asking the writer. The page keeps
# --- rendering the current cycle until then, which is why a prepared February
# --- does not replace January today.
APPLIED=0
set +e
PREP_OUT="$(python3 scripts/reading-list-cycle.py --prepared "$TARGET" 2>>"$ERR_LOG")"
PREP_RC=$?
set -e
log "prepared cycle check (exit $PREP_RC): $PREP_OUT"
if [ "$PREP_RC" -eq 0 ]; then
  set +e
  APPLY_OUT="$(python3 scripts/reading-list-cycle.py --apply-prepared "$TARGET" 2>&1)"
  APPLY_RC=$?
  set -e
  log "applying the prepared cycle (exit $APPLY_RC): $APPLY_OUT"
  if [ "$APPLY_RC" -eq 0 ]; then
    APPLIED=1
  else
    log "the prepared cycle failed validation; falling back to the writer"
  fi
fi

if [ "$APPLIED" -ne 1 ]; then
  # --- The model is the dependency every AI job here has.
  . "$REPO/scripts/ollama-probe.sh"
  ollama_require "$JOB" "$OUT_LOG" || exit 1

  CANDIDATE="$(mktemp -t reading-list-cycle)"
  mv "$CANDIDATE" "$CANDIDATE.json"
  CANDIDATE="$CANDIDATE.json"

  PROMPT="$(python3 scripts/reading-list-cycle.py --prompt "$TARGET" --output "$CANDIDATE")"

  ATTEMPTS="${READING_LIST_CYCLE_ATTEMPTS:-2}"
  TRY=1
  while [ "$TRY" -le "$ATTEMPTS" ]; do
    rm -f "$CANDIDATE"
    set +e
    claude -p "$PROMPT" \
      -n "reading-list-cycle-$TARGET" \
      --permission-mode acceptEdits \
      --append-system-prompt "$WRITER_SAFETY_PROMPT" \
      --allowedTools "Read(./**),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(//tmp/**),Write(//var/folders/**),Edit(//var/folders/**),Glob(./**),Grep(./**)" \
      >> "$OUT_LOG" 2>> "$ERR_LOG"
    RC=$?
    set -e
    log "writer attempt $TRY of $ATTEMPTS finished (exit $RC)"
    if [ "$RC" -eq 0 ] && [ -f "$CANDIDATE" ]; then
      set +e
      APPLY_OUT="$(python3 scripts/reading-list-cycle.py --apply "$CANDIDATE" "$TARGET" 2>&1)"
      APPLY_RC=$?
      set -e
      log "validation (exit $APPLY_RC): $APPLY_OUT"
      if [ "$APPLY_RC" -eq 0 ]; then APPLIED=1; break; fi
    fi
    try_sleep="${READING_LIST_CYCLE_RETRY_SLEEP:-30}"
    [ "$TRY" -lt "$ATTEMPTS" ] && log "attempt $TRY produced nothing usable; retrying in ${try_sleep}s" && sleep "$try_sleep"
    TRY=$((TRY + 1))
  done

  if [ "$APPLIED" -ne 1 ]; then
    log "no cycle could be validated for $TARGET; the list is unchanged"
    "$ALERT" "$JOB" 1 "no valid cycle for $TARGET after $ATTEMPTS attempts; the reading list is unchanged. See $OUT_LOG" || true
    exit 1
  fi
fi

CONCEPT="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["concept"])' data/reading_list_source.json)"

# --- The prose gates the source file does not otherwise reach. The reflection
# --- and notes are published prose living in JSON, and no corpus gate scans
# --- data/, so they are checked here, on the exact text that will render.
PROSE="$(mktemp -t reading-list-prose).md"
python3 scripts/reading-list-cycle.py --emit-prose "$PROSE"
set +e
python3 scripts/check-emdashes.py --file "$PROSE" >> "$OUT_LOG" 2>&1
DASH_RC=$?
python3 scripts/check-prepositions.py --file "$PROSE" >> "$OUT_LOG" 2>&1
PREP_RC=$?
set -e
if [ "$DASH_RC" -ne 0 ] || [ "$PREP_RC" -ne 0 ]; then
  log "prose check failed (em dashes $DASH_RC, prepositions $PREP_RC); reverting the cycle"
  git checkout -- data/reading_list_source.json
  "$ALERT" "$JOB" 1 "the $TARGET prose failed a house rule; the cycle was reverted. See $OUT_LOG" || true
  exit 1
fi

# --- Artifacts and gates, run here rather than by the writer.
python3 scripts/build-reading-list.py >> "$OUT_LOG" 2>&1 || {
  log "artifact build failed; reverting"
  git checkout -- data/reading_list_source.json data/reading_list.json \
    static/downloads/reading-list.pdf static/downloads/reading-list.sha256 2>/dev/null || true
  "$ALERT" "$JOB" 1 "artifact build failed; the cycle was reverted. See $OUT_LOG" || true
  exit 1
}
python3 scripts/check-reading-list.py >> "$OUT_LOG" 2>&1 || {
  log "reading-list gate failed; reverting"
  git checkout -- data/reading_list_source.json data/reading_list.json \
    static/downloads/reading-list.pdf static/downloads/reading-list.sha256 2>/dev/null || true
  "$ALERT" "$JOB" 1 "reading-list gate failed; the cycle was reverted. See $OUT_LOG" || true
  exit 1
}
if ! hugo --gc --minify --quiet >> "$OUT_LOG" 2>&1; then
  log "production build failed; reverting"
  git checkout -- data/reading_list_source.json data/reading_list.json \
    static/downloads/reading-list.pdf static/downloads/reading-list.sha256 2>/dev/null || true
  "$ALERT" "$JOB" 1 "production build failed; the cycle was reverted. See $OUT_LOG" || true
  exit 1
fi

if [ "${READING_LIST_CYCLE_DRY:-0}" = "1" ]; then
  # A dry run must leave the tree as it found it: the candidate has already been
  # applied to the source file by this point, so putting the previous cycle back
  # and regenerating its artifacts is part of the promise, not cleanup.
  log "DRY RUN — $TARGET would be $CONCEPT; restoring the current cycle"
  # The four files were committed together and are consistent at HEAD, so
  # restoring all four is the whole repair. Regenerating them afterwards would
  # rewrite the PDF's own bytes and leave the tree dirty, which is the opposite
  # of what a dry run promises (measured on the first smoke run, 14DEC26).
  git checkout -- data/reading_list_source.json data/reading_list.json \
    static/downloads/reading-list.pdf static/downloads/reading-list.sha256 2>/dev/null || true
  exit 0
fi

# --- Publish: only the four files this run owns.
git add data/reading_list_source.json data/reading_list.json \
  static/downloads/reading-list.pdf static/downloads/reading-list.sha256
git commit -m "content(reading-list): $TARGET is $CONCEPT" >> "$OUT_LOG" 2>&1
git push origin HEAD:main >> "$OUT_LOG" 2>&1

if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/main)" ]; then
  "$ALERT" "$JOB" 1 "push did not land on origin/main; see $OUT_LOG" || true
  exit 1
fi

# --- Delivery: the commit landing is not the pages being built. The PDF is a
# --- static file, so the deployed copy must answer before this counts as done.
PDF_URL="https://www.huffmanwrites.org/downloads/reading-list.pdf"
WANT="$(shasum -a 256 static/downloads/reading-list.pdf | awk '{print $1}')"
DELIVERED=0
for _ in $(seq 1 30); do
  GOT="$(curl -fsS --max-time 20 "$PDF_URL" 2>/dev/null | shasum -a 256 | awk '{print $1}')" || true
  if [ "$GOT" = "$WANT" ]; then DELIVERED=1; break; fi
  sleep 20
done
if [ "$DELIVERED" -ne 1 ]; then
  "$ALERT" "$JOB" 1 "the $TARGET cycle was pushed but the deployed PDF has not answered in ten minutes; see $OUT_LOG" || true
  exit 1
fi

log "published: $TARGET is $CONCEPT"
"$ALERT" "$JOB" 0 "FINDING (not a failure) — the reading list now reads $TARGET · $CONCEPT. The page is live and the PDF has answered." note || true
exit 0
