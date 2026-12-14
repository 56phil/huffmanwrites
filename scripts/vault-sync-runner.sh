#!/bin/bash
# Vault sync runner — invoked by launchd (com.huffmanwrites.vault-sync), daily 07:20 CT.
#
# WHY THIS JOB EXISTS. Every publishing runner mirrors the piece it just wrote
# into ~/SimpleBrain, but a piece published BY HAND — an essay, a summary, a
# reflection — never enters `publish_article`, which is where the mirror lives.
# On 14DEC26 nine summaries were published by hand in one morning and none
# reached the vault; the Monday `weekly-integrity` sweep named them four hours
# later, and that sweep is the only thing that looks (Mon 14:00 and Fri 21:00, so
# a Friday afternoon publish waits up to two and a half days).
#
# This job is the watcher for that absence, and it mirrors rather than reports:
# the repo's rule is that a condition needing a fix gets a job that fixes it
# (`essay-watch`, 04NOV26), not a banner that asks a person to do it again.
#
# WHAT IT DOES. `check-vault-currency.py --list` names the misses as repo-relative
# paths (that is what `--list` is for: one definition of the defect, consumed
# rather than re-derived). Each is mirrored by `scripts/mirror-article.py`, which
# is deterministic — no model, about a second a piece — and which refuses a piece
# the site does not serve, an untracked or uncommitted file, or a vault entry that
# already exists (a merge is the translate session's job). The run is capped so a
# backlog walks down over days instead of running for an hour, and the vault is
# pushed once at the end.
#
# EXIT CODES. 0 when there was nothing to do or everything it tried succeeded —
# including a piece the site is not serving yet, which is the expected state for
# an hour after a push and is left for the next run. 1 only when a mirror actually
# failed or the vault push did, and that raises the shared alert. A daily job
# that banners on the normal case trains its reader to ignore the banner.
#
# INJECTABLE FOR TESTS: VAULT_SYNC_LOG_DIR, VAULT_SYNC_ALERT, SIMPLEBRAIN_ROOT,
# VAULT_SYNC_CAP. Nothing here reads today's date, so there is no clock to pin.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
JOB="vault-sync"
LOG_DIR="${VAULT_SYNC_LOG_DIR:-$HOME/Library/Logs}"
ALERT="${VAULT_SYNC_ALERT:-$REPO/scripts/alert-failure.sh}"
OUT_LOG="$LOG_DIR/vault-sync.out.log"
ERR_LOG="$LOG_DIR/vault-sync.err.log"
VAULT="${SIMPLEBRAIN_ROOT:-$HOME/SimpleBrain}"
CAP="${VAULT_SYNC_CAP:-6}"
mkdir -p "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "$(stamp): $*" >> "$OUT_LOG"; }

cd "$REPO"

log "starting vault sync"

# A machine without the vault has nothing to be behind, and the gate says the
# same in its own words. Exiting 0 keeps the job out of the failure column on a
# fresh clone or in CI.
if [ ! -d "$VAULT" ]; then
  log "no vault at $VAULT — nothing to sync (local-only check)"
  exit 0
fi

misses="$(mktemp "${TMPDIR:-/tmp}/vault-misses-XXXXXX")"
trap 'rm -f "$misses"' EXIT

set +e
python3 scripts/check-vault-currency.py --list --vault "$VAULT" \
  > "$misses" 2>>"$ERR_LOG"
RC=$?
set -e
case "$RC" in
  0) log "nothing to do — every published post has a vault counterpart"
     exit 0 ;;
  1) ;;
  *) log "vault-currency could not run (exit $RC); see $ERR_LOG"
     "$ALERT" "$JOB" "$RC" "vault-currency could not run; see $ERR_LOG" || true
     exit "$RC" ;;
esac

total="$(wc -l < "$misses" | tr -d ' ')"
log "$total published post(s) missing from the vault; mirroring up to $CAP this run"

mirrored=0
absent=0
over_cap=0
failed=0
failed_list=""

while IFS= read -r article; do
  [ -n "$article" ] || continue
  if [ "$mirrored" -ge "$CAP" ]; then
    over_cap=$((over_cap + 1))
    continue
  fi
  rc=0
  python3 scripts/mirror-article.py --file "$article" --vault "$VAULT" \
    --check-live >> "$OUT_LOG" 2>> "$ERR_LOG" || rc=$?
  case "$rc" in
    0)
      log "mirrored $article"
      mirrored=$((mirrored + 1))
      ;;
    1|3)
      # verify-published's vocabulary: 1 settled absence, 3 unconfirmed. Right
      # after a push this is the expected state, and the next run is the answer.
      # A piece that is still absent tomorrow is a delivery problem, and
      # `verify-published`/`sitrep-watchdog` are where that belongs — not a
      # banner from the vault job.
      log "deferred $article — the site is not serving it yet (exit $rc)"
      absent=$((absent + 1))
      ;;
    *)
      log "FAILED $article (exit $rc); see $ERR_LOG"
      failed=$((failed + 1))
      failed_list="$failed_list $article"
      ;;
  esac
done < "$misses"

if [ "$mirrored" -gt 0 ]; then
  # One push for the run. mirror-article commits per piece, so the vault history
  # stays one commit per mirrored article rather than one batch commit.
  if git -C "$VAULT" push -q origin HEAD >> "$OUT_LOG" 2>> "$ERR_LOG"; then
    log "vault pushed"
  else
    log "vault push FAILED; the commits are local"
    "$ALERT" "$JOB" 1 \
      "vault-sync mirrored $mirrored piece(s) but the vault push failed; see $ERR_LOG" || true
    exit 1
  fi
fi

log "finished: mirrored $mirrored, deferred $absent, over cap $over_cap, failed $failed"

if [ "$failed" -ne 0 ]; then
  "$ALERT" "$JOB" 1 \
    "vault-sync could not mirror:$failed_list — see $OUT_LOG" || true
  exit 1
fi
exit 0
