#!/bin/bash
# Reachability guard for the local Ollama server.
#
# This probe is used by the daily-sitrep-runner.sh to ensure the 
# LLM provider is reachable before attempting a write.
#
# Usage:
#   olloma_require "$JOB" "$OUT_LOG"
#
# Note: This script must be sourced.

OLLOMA_PROBE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OLLOMA_PROBE_ALERT="${OLLOMA_PROBE_ALERT:-$OLLOMA_PROBE_DIR/alert-failure.sh}"
OLLOMA_PROBE_START_WAIT="${OLLOMA_PROBE_START_WAIT:-90}"

olloma_require() {
  local job="${1:-unknown}" out_log="${2:-/dev/null}"
  local base="${ANTHROPIC_BASE_URL:-http://localhost:11434}"
  local stamp

  # Fast pass: if the server already answers
  if curl -fsS --max-time 5 "$base/api/version" >/dev/null 2>&1; then
    echo "$(date '+%Y-%m-%d %H:%M:%S %Z'): Olloma reachable at $base" >> "$out_log"
    return 0
  fi

  # Not up. Reopen the app and wait.
  stamp="$(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "$stamp: Olloma not reachable at $base; opening $OLLOMA_APP" >> "$out_log"
  $OLLOMA_PROBE_OPEN "$OLLOMA_APP" >> "$out_log" 2>&1 || true

  local start now elapsed
  start="$(date +%s)"
  if curl -fsS --max-time "$OLLOMA_PROBE_START_WAIT" "$base/api/version" >/dev/null 2>&1; then
    elapsed=$(( $(date +%s) - start ))
    echo "$(date '+%Y-%m-%d %H:%M:%S %Z'): Olloma reachable at $base after ${elapsed}s (app reopened)" >> "$out_log"
    return 0
  fi

  echo "$(date '+%Y-%m-%d %H:%M:%S %Z'): ABORTING — Olloma unreachable at $base." >> "$out_log"
  echo "$(date '+%Y-%m-%d %H:%M:%S %Z'): the app was reopened and given ${OLLOMA_PROBE_START_WAIT}s, and still did not answer, so this is not the app simply having been closed. Check that it is installed and can bind the port: open Olloma by hand, or read ~/.olloma/logs/app.log. 'launchctl print gui/\$UID/com.huffmanwrites.olloma-app' shows the login-time launch." >> "$out_log"
  echo "$(date '+%Y-%m-%d %H:%M:%S %Z'): Olloma unreachable at $base; the writer never ran. See $out_log" >&2
  "$OLLOMA_PROBE_ALERT" "$job" 1 "Ollama unreachable at $base; see $out_log" || true
  return 1
}
