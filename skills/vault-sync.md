# Skill: The Vault Sync Job

`com.huffmanwrites.vault-sync` — daily at 07:20 CT. Keeps `~/SimpleBrain` from
falling behind the site when a piece is published by hand.

## The gap it closes

Every publishing runner mirrors what it wrote into the vault: `publish_article`
calls `publish_simplebrain` immediately after the push is verified. A piece
published **by hand** — an essay, a book summary, a reflection — never enters that
function, so its mirror depends on someone remembering, which is the same shape as
the 09NOV26 failure (`mirror-post.sh` exists for that recovery).

What looks like the safety net, `check-vault-currency.py`, only *names* the
absence, and does so in `weekly-integrity` — Mondays 14:00 and Fridays 21:00. On
14DEC26 nine summaries were published by hand between 08:45 and 12:07 and none
reached the vault; the Monday sweep found them at 14:16. A Friday afternoon
publish would have waited up to two and a half days.

## What it does

1. `python3 scripts/check-vault-currency.py --list --vault "$VAULT"` — the misses
   as repo-relative paths on stdout (the gate's own predicate; the runner does not
   re-derive it). **The `--vault` is load-bearing:** the first end-to-end run
   called the gate without it, so the gate compared the real vault while the
   mirror wrote into the configured one, and the job answered "nothing to do"
   about a vault that was empty. Exit 0 with nothing to do, which costs a tenth of
   a second.
2. For each miss, `python3 scripts/mirror-article.py --file <path> --vault <vault>
   --check-live` — deterministic, no model. It writes `wiki/articles/<slug>.md`,
   inserts and prunes the Recent Highlights line, copies the published file into
   `archive/`, stages exactly those three paths and commits.
3. One `git push` at the end, after every piece in the run has been committed.
4. Cap of 6 pieces per run (`VAULT_SYNC_CAP`), so a large backlog walks down over
   consecutive mornings instead of running for an hour.

## What it will not do, and why each refusal is correct

| Refusal | Why |
|---|---|
| A piece that is not tracked, has uncommitted changes, or is not on `origin/main` | The vault records what the site serves, not what the working tree holds |
| A piece the site does not serve (`verify-published.py` exit 1 or 3) | The expected state for an hour after a push. Logged as deferred, not failed, and the next run is the answer |
| An existing `wiki/articles/<slug>.md` | Merging a note is not mechanical. That is the case `publish_simplebrain` sends to the translate session (`mirror-post.sh --model`) |
| A vault with uncommitted changes to `wiki/index.md` | This job writes that file; committing someone's in-flight edit would attribute it to the mirror |

## Exit codes and alerts

- **0** — nothing to do, or everything it tried succeeded. A deferred piece is not
  a failure: a daily job that banners on the normal case teaches its reader to
  ignore the banner.
- **1** — a mirror actually failed, or the vault push did. Raises
  `scripts/alert-failure.sh vault-sync 1 "<detail>"`.
- Anything else from the gate is a failure of the checker, alerted with its own
  code, because a gate that cannot run is not a gate that found something.

No state file: the gate itself is the state, so there is nothing to go stale and
nothing to live outside the repo.

## Run it by hand

```bash
scripts/vault-sync-runner.sh            # real run, log in ~/Library/Logs/vault-sync.out.log
VAULT_SYNC_CAP=50 scripts/vault-sync-runner.sh   # walk down a whole backlog in one pass
```

To mirror one piece without the job:

```bash
scripts/mirror-post.sh content/posts/essays/<slug>.md          # deterministic, full guards
scripts/mirror-post.sh --model content/posts/essays/<slug>.md  # translate session, for a merge
```

`mirror-article.py --dry-run` prints what it would write and touches nothing.

## Install / change the schedule

The plist lives in `scripts/`; install with a copy into `~/Library/LaunchAgents/`,
then `launchctl bootout gui/$(id -u) com.huffmanwrites.vault-sync` and
`launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/`, and confirm with
`launchctl print gui/$(id -u)/com.huffmanwrites.vault-sync`. `check-plists.py`
warns when the repo copy and the installed copy differ.

## What is deliberately not checked

The gate compares **stems**: a published post must have *some* vault file with its
stem. It does not compare content, so an article amended after its mirror (an
`essay-watch` note, a later revision) leaves a vault copy that is a record of
publication rather than a mirror of the current page. That is a decision, not an
oversight: the vault entry is the piece as published, and a content comparison
would report 146 existing entries as defects. If that contract ever changes, the
change belongs in `check-vault-currency.py` (a hash in the entry footer plus a
`--content` mode) and in `essay-watch` (which amends published essays and does not
mirror them), not in this runner.

## Tests

`TestVaultSync` in `scripts/test_gates.py` pins the wiring: the gate runs with
`--list`, the mirror runs per path with `--check-live`, the cap is applied, the
push happens once, a deferred piece exits 0 and a failed mirror exits 1 with an
alert, and the plist is a single daily dict. `TestMirrorArticle` pins the
deterministic mirror itself against a scratch repo and vault.
