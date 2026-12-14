# Reading-list cycle

The runner for `com.huffmanwrites.reading-list-cycle`: the job that decides next
month's reading-list concept at the end of this one, and publishes it.

## What it is for

`/reading-list/` carries one concept a month, at most five summarized books
chosen for it, a short reflection and a paragraph arguing each pick's place. The rule
the page states is that a month's concept is chosen at the end of the month
before. That is a decision with a date attached, and nothing else in the repo
would notice its absence: the page keeps rendering the old cycle, the build
stays green, and only `check-reading-list.py` prints a reminder in a weekly log.

## What the run does

1. **Date guard.** `scripts/reading-list-cycle.py --check` answers due/not due.
   The plist offers four days a month (28–31 at 23:50) because launchd has no
   "last day"; the runner exits 0 on the other three. If the Mac was asleep, the
   first three days of the next month still count, as long as the source file
   has not been rotated.
2. **The concept is drafted by the model.** `--prompt <month> --output <file>`
   prints a brief naming the pool of summarized books and requiring the writer
   to read the summaries it picks. The writer writes one JSON file.
3. **The runner validates it** against the builder's own rules (3–5 distinct
   picks, real slugs, a real month, a 25+ word reflection, and a note of at least
   25 words that argues the book's place) plus
   two the source file needs of its own: no quotation marks and no URLs in the
   prose. A failed attempt is retried once, then the run alerts and changes
   nothing.
4. **The prose is checked** on the exact text that will render, because the
   reflection and notes live in `data/` where the corpus prose gates do not
   look: `check-emdashes.py --file` and `check-prepositions.py --file` on
   `--emit-prose`. A failure reverts the cycle.
5. **Artifacts, gate, build.** `build-reading-list.py`, `check-reading-list.py`,
   `hugo --gc --minify`. Any failure reverts the four files and alerts.
6. **Publish.** Commits only the four files this run owns, pushes, checks
   `origin/main`, then waits for the deployed PDF's SHA-256 to match, up to ten
   minutes. The commit landing is not the page being built.
7. **A success is a notice.** The shared alert channel is used with a detail
   line opening `FINDING (not a failure)`, the same contract as
   `nord-stream-watch`, and the job exits 0.

## Dependencies the first smoke run found

The first dry run, on 14DEC26, failed twice in ways launchd would have hidden:

- **Credentials.** `claude` with no `ANTHROPIC_API_KEY` falls back to an OAuth
  session that does not exist and dies with "OAuth session expired and could not
  be refreshed". The runner binds `OLLAMA_API_KEY` from the login keychain
  (`huffmanwrites-ollama`), with `~/.secrets` as fallback, exactly as the other
  AI jobs do.
- **TeX.** The PDF is built by pandoc with `xelatex`, which lives in
  `/Library/TeX/texbin`. launchd does not inherit the interactive PATH, so the
  runner prepends that directory; without it the build fails and the cycle is
  reverted.

Both were then re-run end to end with `READING_LIST_CYCLE_TODAY=2026-12-31
READING_LIST_CYCLE_DRY=1`, which produced a validated cycle, passed both prose
checkers, built the artifacts, passed the gate, and left the tree unchanged.

## Dependencies the first smoke run found

The first dry run, on 14DEC26, failed twice in ways launchd would have hidden:

- **Credentials.** `claude` with no `ANTHROPIC_API_KEY` falls back to an OAuth
  session that does not exist and dies with "OAuth session expired and could not
  be refreshed". The runner binds `OLLAMA_API_KEY` from the login keychain
  (`huffmanwrites-ollama`), with `~/.secrets` as fallback, exactly as the other
  AI jobs do.
- **TeX.** The PDF is built by pandoc with `xelatex`, which lives in
  `/Library/TeX/texbin`. launchd does not inherit the interactive PATH, so the
  runner prepends that directory; without it the build fails and the cycle is
  reverted.

Both were then re-run end to end with `READING_LIST_CYCLE_TODAY=2026-12-31
READING_LIST_CYCLE_DRY=1`, which produced a validated cycle, passed both prose
checkers, built the artifacts, passed the gate, and left the tree unchanged.

## A month decided in advance

`data/reading_list_source.json` carries an `upcoming` queue of complete cycles
(month, concept, decided, reflection, picks), in month order. When the job falls
due for a month it runs `--prepared <month>`, promotes that entry into the
current fields and drops it from the queue, rather than asking the writer. The
page keeps rendering the current cycle until the boundary, so February and
March can both be written in December without disturbing January.

`check-reading-list.py` validates every queued cycle like any other, requires
the months to run forward, and fails if the queue does not start with the month
after the current one. `TestReadingListCycle` pins that a queued cycle is found by month, that
promotion removes only that entry, that an out-of-order queue is refused, and
that a month with no queued cycle is refused.

## Retiring a cycle

When a queued cycle is promoted, the outgoing one is appended to
`data/reading_list_archive.json` before the source file is rewritten, expanded
to titles, authors and URLs so a later summary rename cannot change what a past
month held. The page renders the archive under "Previous months".
`archive_current` is idempotent (a month is archived once), and the gate checks
the archive's order, its shape and that it does not overlap the live cycle.

## Running it by hand

```bash
# would it run today?
python3 scripts/reading-list-cycle.py --check
python3 scripts/reading-list-cycle.py --check --today 2026-12-31

# the whole job, with the clock faked and nothing committed
READING_LIST_CYCLE_TODAY=2026-12-31 READING_LIST_CYCLE_DRY=1 \
  scripts/reading-list-cycle-runner.sh
```

`READING_LIST_CYCLE_DRY=1` stops before the commit. `READING_LIST_CYCLE_TODAY`
fakes the date. `READING_LIST_CYCLE_ATTEMPTS` and
`READING_LIST_CYCLE_RETRY_SLEEP` bound the writer retries.

## Changing a concept after it publishes

One edit and one command, no job involvement:

1. Edit `data/reading_list_source.json` — the concept, the reflection, a pick or
   note. The month and `decided` date stay as the job wrote them.
2. `python3 scripts/build-reading-list.py`
3. `python3 scripts/check-reading-list.py` (it fails on anything the builder
   would not have produced), then commit and push.

## When to uninstall it

If the list stops rotating on purpose, boot the plist out and delete it from
`~/Library/LaunchAgents/` — the repo copy stays as the record. The weekly
corpus gate's past-month reminder will keep naming the stale cycle either way.
