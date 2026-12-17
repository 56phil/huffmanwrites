#!/bin/bash
# Weekly SimpleBrain wiki check & fix runner.
# Invoked by launchd (com.huffmanwrites.wiki-check) every Monday at 13:30 CT.
# Runs the wiki-check-and-fix audit prompt against the SimpleBrain repo.
set -euo pipefail

# launchd does not source the shell, so PATH misses ~/.local/bin (claude).
# Export the full interactive PATH explicitly.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

SB="/Users/prh/Developer/SimpleBrain"
PROMPT_FILE="$SB/prompts/wiki-check-and-fix.md"
# Derived from this script's own location, never a path baked in here: in CI the
# checkout sits elsewhere, so a hardcoded "/Users/<who>/Developer/<repo>" names a
# missing file, python3 exits 2, and the Pages deploy goes red (2026-10-08). A
# test in scripts/test_gates.py holds the rule for every script under scripts/.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$REPO/scripts/writer-safety.sh"
# Shared failure alert, kept in the huffmanwrites repo alongside the other
# runners so all four jobs report failures the same way.
ALERT="$REPO/scripts/alert-failure.sh"
LOG_DIR="$HOME/Library/Logs"
OUT_LOG="$LOG_DIR/wiki-check.out.log"
ERR_LOG="$LOG_DIR/wiki-check.err.log"
# Timestamp each event as it happens: a single STAMP captured at start stamped
# every line with the run's start time, hiding how long the audit and push took.
stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }

# Provider routing: Claude Code appends /v1/messages to ANTHROPIC_BASE_URL,
# so the base URL must NOT carry a /v1 suffix (Ollama serves Anthropic-format
# requests at /v1/messages). Model id must match `ollama list` exactly.
# Policy (Philip, 2026-09-06): no Anthropic or OpenAI resources. The only AI
# API keys available are FAL and Ollama; Ollama may be local or cloud. Auth
# uses OLLAMA_API_KEY from the login keychain (huffmanwrites-ollama), with
# ~/.secrets as fallback. Without it, ANTHROPIC_API_KEY is empty and claude
# falls back to the OAuth login.
OLLAMA_KEY="$(security find-generic-password -a "$USER" -s huffmanwrites-ollama -w 2>/dev/null)"
[ -z "$OLLAMA_KEY" ] && OLLAMA_KEY="$(grep -oE 'OLLAMA_API_KEY="[^"]+"' "$HOME/.secrets" 2>/dev/null | head -1 | cut -d'"' -f2)"
export ANTHROPIC_API_KEY="${OLLAMA_KEY:-}"
export ANTHROPIC_BASE_URL="http://localhost:11434"
export ANTHROPIC_MODEL="deepseek-v4.1-flash:cloud"
# The model has a 1M context window; Claude Code assumes 200k for
# unrecognized model ids. Set the real window so the audit can scan the
# whole vault without auto-compact truncation.
export CLAUDE_CODE_MAX_CONTEXT_TOKENS=1048576

# Override for manual test runs: WIKI_CHECK_PROMPT="Reply with exactly: SMOKE-OK"
# Note: no apostrophes inside the ${VAR:-...} default; bash 3.2 mis-parses them.
PROMPT="${WIKI_CHECK_PROMPT:-Read $PROMPT_FILE and follow it exactly. Run the wiki check and fix pass on the SimpleBrain repo at $SB.}"

# Reachability guard: fail loudly and early if the local Ollama server is down.
# This runner does not source the publish library, so JOB is bound here for the
# alert the guard raises. See scripts/ollama-probe.sh.
JOB="wiki-check"
. "$REPO/scripts/ollama-probe.sh"
ollama_require "$JOB" "$OUT_LOG" || exit 1

cd "$SB"

echo "$(stamp): starting wiki check & fix run" >> "$OUT_LOG"

set +e
claude -p "$PROMPT" \
  -n "wiki-check-$(date '+%Y-%m-%d')" \
  --permission-mode acceptEdits \
  --append-system-prompt "$WRITER_SAFETY_PROMPT" \
  --allowedTools "Read(./wiki/**),Read(./prompts/**),Read(./archive/**),Read(./raw/**),Read(./*.md),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(./wiki/**),Edit(./wiki/**),Write(./archive/**),Edit(./archive/**),Write(//tmp/**),Write(//var/folders/**),Glob(./wiki/**),Glob(./raw/**),Grep(./wiki/**),Grep(./raw/**),Bash(git -C $SB status *),Bash(git -C $SB diff *),Bash(git -C $SB log *),Bash(git -C $SB show *),Bash(git -C $SB add *),Bash(git -C $SB commit *),Bash(git -C $SB mv *),Bash(git -C $SB rev-parse *),Bash(git -C $SB ls-files *),Bash(md5 *),Bash(cmp *),Bash(diff $SB/wiki/*),Bash(mv $SB/*),Bash(rm /Users/prh/Developer/SimpleBrain/wiki/*),Bash(mkdir *)" \
  >> "$OUT_LOG" 2>> "$ERR_LOG"
RC=$?
set -e

if [ "$RC" -eq 0 ]; then
  # The audit prompt commits but does not push; push any commits it made.
  set +e
  git -C "$SB" push >> "$OUT_LOG" 2>> "$ERR_LOG"
  PUSH_RC=$?
  set -e
  if [ "$PUSH_RC" -ne 0 ]; then
    echo "$(stamp): push failed (exit $PUSH_RC)" >> "$OUT_LOG"
    "$ALERT" "wiki-check" "$PUSH_RC" "push failed; see $OUT_LOG" || true
    exit "$PUSH_RC"
  fi
  echo "$(stamp): push OK" >> "$OUT_LOG"
fi

echo "$(stamp): run finished (exit $RC)" >> "$OUT_LOG"

# Unattended job: a non-zero exit used to leave nothing but a log line.
# No-op on success. `|| true` keeps a missing/failing alert from replacing the
# job's real exit code under `set -e`.
"$ALERT" "wiki-check" "$RC" "see $OUT_LOG" || true

exit "$RC"
