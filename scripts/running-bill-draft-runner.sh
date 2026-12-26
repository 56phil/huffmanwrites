#!/bin/bash
# Running Bill draft runner — invoked by launchd (com.huffmanwrites.running-bill-draft)
# on Thursday at 08:00 CT.
#
# WHY THIS JOB EXISTS. Philip, 14DEC26: "Schedule the Running Bill for Thursday
# morning." The column is written by hand and Philip reads it before it posts;
# what Thursday buys is the writing, a day before the review. Nothing here
# publishes, commits or pushes: the draft lands at
# content/posts/essays/running-bill-<Friday>.md with `draft: true` and stays in the
# working tree for a person to read.
#
# WHAT IT WILL NOT DO. It will not overwrite a draft that already exists — a hand
# edit outranks a scheduled one, and the 18DEC26 installment was drafted three
# days before this job's first Thursday could have fired. It will not draft
# without the ledger: `running-bill-figures.py` is the column's spine, and a
# column without it is a mood with citations.
#
# THE GATES ARE THE REVIEW'S FIRST TEN MINUTES, run here so the reviewer does not
# spend them: the draft's shape (plate, date in the title, attribution, sources
# dated inside the seven-day window, length), the two prose rules, the hero paths,
# and both builds. A failure leaves the file in place and alerts; it does not
# delete work a person may want to fix.
#
# SMOKE: RUNNING_BILL_DRAFT_SMOKE=1 replaces the brief with a one-line reply, so
# the wiring can be exercised without spending a draft. RUNNING_BILL_DRAFT_TODAY
# pins the clock for the date guard.
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$REPO/scripts/writer-safety.sh"
JOB="running-bill-draft"
LOG_DIR="${RUNNING_BILL_DRAFT_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${RUNNING_BILL_DRAFT_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/running-bill-draft.out.log"
ERR_LOG="$LOG_DIR/running-bill-draft.err.log"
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
if [ -n "${RUNNING_BILL_DRAFT_TODAY:-}" ]; then
  TODAY_ARGS=(--today "$RUNNING_BILL_DRAFT_TODAY")
fi

log "starting Running Bill draft"

set +e
CHECK="$(python3 scripts/running-bill-draft.py --check ${TODAY_ARGS[@]+"${TODAY_ARGS[@]}"} 2>>"$ERR_LOG")"
RC=$?
set -e
log "date check (exit $RC): $CHECK"
case "$RC" in
  0) ;;
  3) exit 0 ;;
  5)
    log "a draft already exists for that Friday; not overwriting a hand edit"
    exit 0
    ;;
  *)
    log "the date check failed; see $ERR_LOG"
    "$ALERT" "$JOB" "$RC" "running-bill-draft could not decide whether it is due; see $ERR_LOG" || true
    exit "$RC"
    ;;
esac

TARGET="$(printf '%s\n' "$CHECK" | awk '{print $2}')"
ARTICLE="$(printf '%s\n' "$CHECK" | awk '{print $3}')"
log "drafting $TARGET at $ARTICLE"

# The model is the dependency every AI job here has.
. "$REPO/scripts/ollama-probe.sh"
ollama_require "$JOB" "$OUT_LOG" || exit 1

FIGURES="$(mktemp -t running-bill-figures)"
trap 'rm -f "$FIGURES"' EXIT
set +e
python3 scripts/running-bill-figures.py > "$FIGURES" 2>>"$ERR_LOG"
FRC=$?
set -e
if [ "$FRC" -ne 0 ] || [ ! -s "$FIGURES" ]; then
  log "the figures collector failed (exit $FRC); no draft without its ledger"
  "$ALERT" "$JOB" 1 "running-bill-figures failed, so no draft was written. See $ERR_LOG" || true
  exit 1
fi
log "ledger collected: $(head -4 "$FIGURES" | tr '\n' ' ')"

PROMPT="$(python3 scripts/running-bill-draft.py --prompt --date "$TARGET" --figures "$FIGURES")"
if [ "${RUNNING_BILL_DRAFT_SMOKE:-0}" = "1" ]; then
  PROMPT="Reply with exactly: SMOKE-OK"
fi

report_model_env
set +e
claude -p "$PROMPT" \
  -n "running-bill-draft-$TARGET" \
  --permission-mode acceptEdits \
  --append-system-prompt "$WRITER_SAFETY_PROMPT" \
  --allowedTools "Read(./**),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(./content/posts/essays/**),Edit(./content/posts/essays/**),Write(//tmp/**),Write(//var/folders/**),Glob(./**),Grep(./**),WebSearch,WebFetch,Bash(date *),Bash(mkdir *),Bash(python3 scripts/check-emdashes.py*),Bash(python3 scripts/check-prepositions.py*),Bash(python3 scripts/check-column-quotes.py*)" \
  >> "$OUT_LOG" 2>> "$ERR_LOG"
WRC=$?
set -e
log "writer finished (exit $WRC)"

if [ "${RUNNING_BILL_DRAFT_SMOKE:-0}" = "1" ]; then
  log "SMOKE MODE — no draft expected; exiting 0"
  exit 0
fi

if [ "$WRC" -ne 0 ] || [ ! -f "$ARTICLE" ]; then
  log "the writer produced no draft at $ARTICLE"
  "$ALERT" "$JOB" 1 "no Running Bill draft for $TARGET was written. See $OUT_LOG" || true
  exit 1
fi

# The gates the reviewer would otherwise run first.
set +e
python3 scripts/running-bill-draft.py --validate "$ARTICLE" --date "$TARGET" >> "$OUT_LOG" 2>&1
VRC=$?
python3 scripts/check-emdashes.py --file "$ARTICLE" >> "$OUT_LOG" 2>&1
DRC=$?
python3 scripts/check-prepositions.py --file "$ARTICLE" >> "$OUT_LOG" 2>&1
PRC=$?
python3 scripts/check-hero-paths.py >> "$OUT_LOG" 2>&1
HRC=$?
# Online, and only exit 1 is a failure here. Exit 3 means no page carrying a
# quotation could be read (a bot wall answers 403, and the CRS product answers
# 200 with a "Just a moment" interstitial), which is a fact about the checker and
# not about the draft: it is logged and the run continues. Exit 4 means the file
# has no ## Sources block, which the shape gate has already failed.
python3 scripts/check-column-quotes.py --file "$ARTICLE" >> "$OUT_LOG" 2>&1
QRC=$?
hugo --gc --minify --quiet >> "$OUT_LOG" 2>&1
B1=$?
TMPD="$(mktemp -d)"
# `--buildFuture` is load-bearing: a draft for Friday is dated Friday 07:00, which
# is future-dated when this runs on Thursday, and `buildFuture: false` drops it from
# the draft build too. Measured 14DEC26: `--buildDrafts` alone rendered nothing for
# running-bill-2026-12-18.md, so the build "passed" without ever rendering the draft.
hugo --gc --minify --buildDrafts --buildFuture --destination "$TMPD" --quiet >> "$OUT_LOG" 2>&1
B2=$?
set -e
rm -rf "$TMPD"
log "gates: draft-shape $VRC, em-dashes $DRC, prepositions $PRC, quotations $QRC, hero-paths $HRC, builds $B1/$B2"

if [ "$VRC" -ne 0 ] || [ "$DRC" -ne 0 ] || [ "$PRC" -ne 0 ] \
   || [ "$QRC" -eq 1 ] || [ "$HRC" -ne 0 ] || [ "$B1" -ne 0 ] || [ "$B2" -ne 0 ]; then
  log "a gate failed; the draft is left in place for repair, not published"
  "$ALERT" "$JOB" 1 "the $TARGET draft failed a gate (shape $VRC, dashes $DRC, preps $PRC, quotations $QRC, heroes $HRC, builds $B1/$B2); it is uncommitted and unpublished. See $OUT_LOG" || true
  exit 1
fi

log "draft ready: $ARTICLE (uncommitted, for review)"
"$ALERT" "$JOB" 0 "DRAFT READY (not a failure) — $TARGET is drafted and every gate is green. It is uncommitted in the working tree; read it, then publish on Friday." note || true
exit 0
