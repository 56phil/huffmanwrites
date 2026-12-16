#!/bin/bash
# Install this repo's git hooks (currently one: pre-push).
#
# `.git` is not versioned, so a hook that lives only there exists on exactly one
# machine and dies with the next clone. The hook is tracked at
# `scripts/hooks/pre-push` and linked into `.git/hooks`, which is why a fresh
# clone owes this one command:
#
#     scripts/install-hooks.sh
#
# A symlink rather than a copy, so an edit to the tracked file takes effect
# without reinstalling. `core.hooksPath` is honoured: `git rev-parse --git-path
# hooks` answers with whatever git would actually read.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_hook="$REPO/scripts/hooks/pre-push"
hooks_dir="$(git -C "$REPO" rev-parse --git-path hooks)"

case "$hooks_dir" in
  /*) ;;
  *) hooks_dir="$REPO/$hooks_dir" ;;
esac

if [ ! -f "$source_hook" ]; then
  echo "install-hooks: no hook at $source_hook" >&2
  exit 1
fi

mkdir -p "$hooks_dir"
chmod +x "$source_hook"
ln -sf "$source_hook" "$hooks_dir/pre-push"

echo "installed: $hooks_dir/pre-push -> $source_hook"
