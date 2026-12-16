#!/bin/bash
# Print the path of a python3 that matches the interpreter CI is pinned to.
#
# WHY. The pre-push hook must run the suite on the interpreter the pin names,
# and `command -v python3` does not promise that. A git client launched from the
# Finder or the Dock inherits `/usr/bin:/bin`, where macOS ships a stub
# `python3` at 3.9.6; measured 16DEC26, the hook then ran the suite under 3.9.6,
# which reported two failures — the frontmatter gate's date parsing and
# `TestPythonPin` itself — and blocked a push over tests that pass everywhere
# else. The fix is to resolve the interpreter the same way CI does, from the
# pin, rather than trusting whatever the launching process had on PATH.
#
# ORDER. Whatever `python3` resolves to here first, because a shell run should
# honour the user's own choice when it is the right version; then Homebrew's and
# /usr/local's locations, which is where a GUI launch finds nothing. A candidate
# counts only if its version is exactly the pin.
#
# Usage: scripts/pinned-python.sh [PIN]     (PIN defaults to the workflow's)
# Exit 0 and print the path; exit 1 with the reason when nothing matches.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKFLOW="$REPO/.github/workflows/hugo.yml"

pin="${1:-}"
if [ -z "$pin" ]; then
  pin="$(sed -n "s/.*python-version: '\([0-9][0-9.]*\)'.*/\1/p" "$WORKFLOW" | head -1)"
fi
if [ -z "$pin" ]; then
  echo "pinned-python: no python-version pin in $WORKFLOW, so there is nothing to match" >&2
  exit 1
fi

for cand in "$(command -v python3 2>/dev/null || true)" \
            /opt/homebrew/bin/python3 \
            /usr/local/bin/python3; do
  [ -n "$cand" ] && [ -x "$cand" ] || continue
  have="$("$cand" -c 'import platform; print(platform.python_version())' 2>/dev/null)" || continue
  if [ "$have" = "$pin" ]; then
    printf '%s\n' "$cand"
    exit 0
  fi
done

echo "pinned-python: no interpreter matching $pin; python3 on PATH is $(command -v python3 2>/dev/null || echo nothing)" >&2
exit 1
