#!/bin/bash
# Shared publish tail for the scheduled weekly report jobs.
#
# SOURCED, not executed: `. "$REPO/scripts/publish-report.sh"`.
#
# Why this exists as a library. Three jobs now publish unattended (Senate,
# docket, Chiefs — Philip, 2026-09-27: "publish weekly reports that have an exit
# code of 0 after passing all gates"). The Chiefs runner had already solved this
# and its comments record why each part is shaped the way it is. Copying that
# shape into two more runners would give three places to drift, and drift of
# exactly this kind has already shipped once: the `featuredOnHome` requirement
# lived in one skill and not another, and five Senate reports published without
# reaching the home feed. So the tail lives here, once, and each runner supplies
# only what is genuinely specific to its series.
#
# What the caller must have set before sourcing:
#   REPO      absolute path to the huffmanwrites checkout
#   OUT_LOG   append-only run log
#   ERR_LOG   append-only error log
#   JOB       the launchd label suffix, e.g. senate-report
# and must define `stamp()` (the library defines it if missing).
#
# Everything below assumes `set -euo pipefail` in the caller and is written to
# survive it: every command that may legitimately fail is guarded, and no
# function changes the caller's exit status on a path that is not a failure.
#
# Dry run. `REPORT_DRY_RUN=1` runs everything up to and including verification and
# then stops without touching git or SimpleBrain. A pipeline that publishes
# unreviewed must be provable without being performed, and with three jobs now
# on this path the switch is generic rather than one job's private flag.
# `REPORT_SKIP_SIMPLEBRAIN=1` skips only the mirror. The Chiefs runner maps its
# historical CHIEFS_* names onto these so its documented behaviour is unchanged.

if ! declare -f stamp >/dev/null 2>&1; then
  stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
fi

# The caller MUST have bound JOB before sourcing. The library expands it inside
# publish_article (the SESSION_STATE entry, the commit message) and in every
# alert-failure.sh call, all under the caller's `set -u`. Naming it here turns an
# unbound JOB into a sentence about the contract instead of the cryptic
# "publish-report.sh: line 250: JOB: unbound variable" the docket and senate
# runners produced on their first real publish (2026-10-03) — a failure that
# happens only when the pipeline runs to completion, after the writer and every
# gate have already succeeded, so a dry run can never surface it.
: "${JOB:?publish-report.sh requires JOB (the launchd label suffix) to be set by the caller}"

# Accept either the generic switch or the job's historical name.
report_dry_run() { [ "${REPORT_DRY_RUN:-0}" = "1" ] || [ "${CHIEFS_DRY_RUN:-0}" = "1" ]; }
report_skip_simplebrain() { [ "${REPORT_SKIP_SIMPLEBRAIN:-0}" = "1" ] || [ "${CHIEFS_SKIP_SIMPLEBRAIN:-0}" = "1" ]; }

# ---------------------------------------------------------------------------
# Model auth for the mirror session, resolved here rather than only in the
# runner.
#
# The publishing runners bind ANTHROPIC_API_KEY from the Ollama keychain before
# they source this library, and a scheduled run therefore works. The gap is a
# MANUAL recovery session that sources this library directly and inherits only
# the interactive shell's environment, with no key. It shipped twice — 2026-10-06
# (Chiefs) and 2026-10-11 (Senate), both on a hand-run recovery:
#
#   Failed to authenticate: OAuth session expired and could not be refreshed
#
# Measured 2026-10-11: `claude` with ANTHROPIC_API_KEY set reaches the local
# server; without it, it falls back to a stale OAuth token, prints exactly that
# line, and exits 1. The site publish is unaffected (the article is already
# live), but all five mirror checks fail and the vault goes without the piece.
#
# Resolving it here makes the mirror step self-sufficient: any caller, scheduled
# or by hand, gets the same working environment, and a future recovery session
# need not know the key exists. It reads the same two homes in the same order the
# runners do (login keychain, then ~/.secrets), so there is still one rule.
report_model_env() {
  export ANTHROPIC_BASE_URL="${ANTHROPIC_BASE_URL:-http://localhost:11434}"
  export ANTHROPIC_MODEL="${ANTHROPIC_MODEL:-deepseek-v4.1-flash:cloud}"
  if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
    local key
    key="$(security find-generic-password -a "$USER" -s huffmanwrites-ollama -w 2>/dev/null)"
    [ -z "$key" ] && key="$(grep -oE 'OLLAMA_API_KEY="[^"]+"' "$HOME/.secrets" 2>/dev/null | head -1 | cut -d'"' -f2)"
    [ -n "$key" ] && export ANTHROPIC_API_KEY="$key"
  fi
}

# ---------------------------------------------------------------------------
# The content gate list, in ONE place.
#
# This moved here from the three runners because the gate sets had already
# drifted. The ninety-days runner ran only the offline link check and the four
# prose gates, so when its run added two gallery cards across a page boundary
# with no page stub on 2026-10-01, `check-gallery-pages` — which would have
# caught the 404 before a deploy — was not in its list and the defect was
# invisible to the job that caused it. A gate nobody runs is a gate that does
# not exist, and three copies of a list is how the featuredOnHome rule came to
# live in one skill and not another.
#
# `run_report_gates <article> [--plate <basename>] [--published]`
#
#   default (no --published)  the set for a series that PUBLISHES (Senate,
#                             docket, Chiefs). Includes the online link sweep
#                             with --titles, the frontmatter gate, the
#                             corpus-wide hero check, the render check, the
#                             gallery check, and the series-post check.
#   --published               force the publishing set (currently the default).
#   --plate <basename>        pin the series hero plate (e.g. 105-senate-race-report).
#
# The ninety-days job is a DRAFTING job whose pieces are not a declared series,
# so it does not call this; it runs the prose and link gates on the whole corpus
# via report_gate() instead (see its runner). A series that later publishes can
# adopt this function unchanged.
#
# A gate failure sets GATE_FAILED=1; the caller decides what that costs (abort
# the push in a publishing job).
# ---------------------------------------------------------------------------
GATE_FAILED=0
run_gate() {
  local label="$1"; shift
  local out rc
  set +e
  out="$(python3 "$@" 2>&1)"
  rc=$?
  set -e
  if [ "$rc" -ne 0 ]; then
    echo "$(stamp): gate FAILED [$label] (exit $rc)" >> "$OUT_LOG"
    printf '%s\n' "$out" >> "$ERR_LOG"
    GATE_FAILED=1
  else
    echo "$(stamp): gate OK [$label]" >> "$OUT_LOG"
  fi
}

run_report_gates() {
  local article="$1"; shift
  local plate="" want_published=1
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --plate) plate="$2"; shift 2 ;;
      --draft) want_published=0; shift ;;
      *) shift ;;
    esac
  done
  GATE_FAILED=0

  # The frontmatter gate reads the artifact the way a publisher does. `draft:
  # true` left in place is the failure that matters most: commit and push would
  # succeed, every other gate would report OK, and the deploy would carry
  # nothing. `--hero-plate` pins the series plate, which the skill says to copy
  # verbatim — this is what makes "verbatim" checkable rather than trusted.
  #
  # `check-content-frontmatter.py` then reads EVERY content file, the same way
  # `check-hero-paths` below does: `lastmod` on the post being published, and the
  # fields the book pages depend on. It runs in CI, which is too late for a
  # runner: a job that omits `lastmod` would commit, push, report every gate
  # green, and fail the DEPLOY — the article is on `main` and the site does not
  # carry it. Added 2026-10-08, the day the corpus-wide gate was written.
  if [ "$want_published" -eq 1 ]; then
    if [ -n "$plate" ]; then
      run_gate "check-report-frontmatter" "$REPO/scripts/check-report-frontmatter.py" \
        --file "$article" --hero-plate "$plate"
    else
      run_gate "check-report-frontmatter" "$REPO/scripts/check-report-frontmatter.py" \
        --file "$article"
    fi
    run_gate "check-content-frontmatter" "$REPO/scripts/check-content-frontmatter.py"
  fi

  run_gate "check-quotes --file"     "$REPO/scripts/check-quotes.py"       --file "$article"
  # The NARROW half of quotation fidelity. `check-quotes.py --online` is inert on
  # a report: it audits epigraph-shaped attributions (`"quote" — Author`) and a
  # newspaper footnote is not that shape, so it scans this article as "0
  # attributions" and verifies nothing. This gate checks the one thing that is
  # both checkable and was actually wrong — a quoted person-name DETAIL (middle
  # initial or generational suffix) that does not appear on any page the line
  # cites. The 2026-10-04 report quoted "Daniel J. Sullivan Jr." where the source
  # says "Daniel J. Sullivan"; every other gate reported OK. A general
  # every-quotation check was tried and rejected: it reported 70 false positives
  # on that same report (titles, ellipses, paywalled pages), and a gate that
  # fails correct reports is worse than none.
  run_gate "check-quote-names --online" "$REPO/scripts/check-quote-names.py" --file "$article" --online
  # Wikipedia may be used to find a source; it may never be the source a claim
  # rests on (rule adopted 23DEC26). `--file` mode has no baseline, so any
  # wikipedia.org citation in the piece being published aborts the push. A
  # runner that finds its writer citing an encyclopedia has a writer to correct,
  # not a citation to keep.
  run_gate "check-primary-sources --file" "$REPO/scripts/check-primary-sources.py" --file "$article"
  run_gate "check-links --check"     "$REPO/scripts/check-links.py"        --check
  # `--online --titles` is not optional for a publishing job. It fetches every
  # URL the report cites and compares the page's own <title> against the
  # citation's link text — the ONLY check in this repo that catches a link
  # resolving to the wrong page, CLAUDE.md's most dangerous failure, invisible
  # to a status code because the URL returns 200. A corpus sweep cannot see a
  # brand-new file, so it must run here, scoped with --file. DEAD links fail
  # this; a title mismatch is printed for the log and does not, because the
  # comparison is a heuristic and failing a correct citation is worse.
  run_gate "check-links --online"    "$REPO/scripts/check-links.py"        --file "$article" --online --titles
  run_gate "check-emdashes --file"   "$REPO/scripts/check-emdashes.py"     --file "$article"
  run_gate "check-prepositions --file" "$REPO/scripts/check-prepositions.py" --file "$article"
  # Corpus-wide hero check: the frontmatter gate reads this article's own paths,
  # and this reads every hero in content/, so a path already broken elsewhere
  # cannot ride along into a deploy.
  run_gate "check-hero-paths"        "$REPO/scripts/check-hero-paths.py"
  run_gate "check-render-integrity"  "$REPO/scripts/check-render-integrity.py"
  # NOTE: the corpus entries below are the deterministic set. The ONLINE corpus
  # set — the one only the weekly job can run — lives once in
  # `scripts/corpus-gates.sh`, and `test_gates.py` asserts that job runs it and
  # that no gate is orphaned. A gate added here but not there (or the reverse)
  # is how `check-quote-names.py` guarded the publishing path for four days and
  # nothing else.
  # A new gallery card can cross a page boundary and leave every gallery link to
  # that page pointing at a 404. This is the gate the ninety-days run lacked.
  run_gate "check-gallery-pages"     "$REPO/scripts/check-gallery-pages.py"
  # A published installment of a series must carry `featuredOnHome: true`, or it
  # reaches no reader from the home page: the feed takes its five Recent Posts
  # from flagged posts only, and more than five are already flagged.
  run_gate "check-series-posts"      "$REPO/scripts/check-series-posts.py" --file "$article"
}
report_gates_failed() { [ "$GATE_FAILED" -ne 0 ]; }

# The two verification builds every report job runs. TWO, and both matters: the
# production build excludes `draft: true`, so it says nothing about the file a
# drafting job just wrote; the drafts build renders that file to a scratch
# destination (not public/, which deploys and which site-audit crawls).
# `report_build <article>` sets BUILD_FAILED.
#
# `public/` is deleted before the production build, and that is the fix for a
# shipped failure rather than tidiness. Hugo writes into `public/` and does not
# remove what it did not write, so anything left there by an earlier `hugo
# server` run survives into the tree `check-render-integrity` reads. Measured
# 19DEC26: the 06:00 SITREP passed every gate but that one, which reported eleven
# broken local references — nine to `/livereload.js?port=1319`, a tag only a dev
# server emits, and four Blue Sky routes the sources no longer supply — and the
# job refused to publish an edition that was already written and correct. The
# article was never implicated; a previous session's build output was. `public/`
# is generated output and gitignored, so a clean rebuild costs nothing and this
# class of false accusation cannot recur.
report_build() {
  local article="$1"
  local dest
  dest="$(mktemp -d "${TMPDIR:-/tmp}/hugo-drafts-XXXXXX")"
  BUILD_FAILED=0
  echo "$(stamp): running verification builds" >> "$OUT_LOG"
  rm -rf "$REPO/public"
  local flags out rc
  for flags in "--gc --minify" "--gc --minify --buildDrafts --destination $dest"; do
    set +e
    out="$(hugo $flags 2>&1)"
    rc=$?
    set -e
    if [ "$rc" -ne 0 ]; then
      echo "$(stamp): build FAILED [$flags] (exit $rc)" >> "$OUT_LOG"
      printf '%s\n' "$out" >> "$ERR_LOG"
      BUILD_FAILED=1
    else
      echo "$(stamp): build OK [$flags]" >> "$OUT_LOG"
    fi
  done
  rm -rf "$dest"
}

# ---------------------------------------------------------------------------
# Pre-run tree guard. Must be called BEFORE the writer runs.
#
# The runner commits exactly two things: the article and SESSION_STATE.md. Two
# distinct hazards, handled differently because they are not the same hazard.
#
# **SESSION_STATE.md dirty is a refusal.** The runner inserts its entry by
# splitting that file at an anchor, so a file already carrying someone else's
# uncommitted edits would have those edits committed under this run's message
# and attributed to this job. That is someone else's work in this report's
# commit, and there is no safe way to publish around it. Refuse and alert.
#
# **The article path dirty is a clean-up, not a refusal.** A same-day re-run
# legitimately regenerates today's report in place, and a crashed earlier run
# leaves a stale file at exactly this path. Either way the file is about to be
# written again, and the dangerous outcome is not "it gets overwritten" — it is
# "the writer fails, and the runner then commits a stale draft under this run's
# title". So the stale copy is removed BEFORE the writer runs: after that the
# file either exists because this run wrote it, or it does not exist and the run
# aborts. Both are correct; neither can publish old text.
# ---------------------------------------------------------------------------
publish_preflight() {
  local article="$1"
  local pre_status branch

  # Off `main` is a refusal, and it is checked first because the damage is
  # invisible everywhere else: `publish_article` pushes with a bare `git push`,
  # which pushes the CHECKED-OUT branch's upstream. A run started on a feature
  # branch therefore commits the report there, the push succeeds, no reader ever
  # sees the piece, and no alert fires — with every gate above reporting OK.
  #
  # Nearly shipped 2026-11-05: a session finished by moving its own commit onto
  # a branch for review, and left the repository checked out there. The next
  # scheduled publish would have gone to that branch.
  #
  # A detached HEAD is allowed on purpose. The documented Codex path
  # (`git push origin HEAD:main`) deploys from a detached worktree, and there a
  # bare `git push` fails for want of an upstream, which raises the existing
  # push-failure alert. That case is loud; this guard is for the quiet one.
  branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
  if [ "$branch" != "main" ] && [ "$branch" != "HEAD" ]; then
    echo "$(stamp): REFUSING TO RUN — the checkout is on branch '$branch', not main." >> "$OUT_LOG"
    echo "$(stamp): this tail pushes the checked-out branch, so the report would reach no reader" >> "$OUT_LOG"
    "$REPO/scripts/alert-failure.sh" "$JOB" 1 \
      "the checkout is on branch '$branch', not main; see $OUT_LOG" || true
    exit 1
  fi

  pre_status="$(git status --porcelain)"
  if [ -n "$pre_status" ]; then
    echo "$(stamp): NOTE — the working tree was not clean before the run:" >> "$OUT_LOG"
    printf '%s\n' "$pre_status" >> "$OUT_LOG"
  fi

  if [ -n "$(git status --porcelain -- SESSION_STATE.md)" ]; then
    # A dry run never reaches publish_article, so it never commits
    # SESSION_STATE.md and the hazard this guard exists for cannot occur.
    # Refusing anyway would make an off-date dry run (see the docket start-guard
    # override) impossible while any unrelated work sits in the tree, and a
    # pipeline that cannot be exercised is the thing the override is for.
    if report_dry_run; then
      echo "$(stamp): SESSION_STATE.md is dirty, but this is a DRY RUN — nothing will be committed." >> "$OUT_LOG"
    else
      echo "$(stamp): REFUSING TO RUN — SESSION_STATE.md is already dirty:" >> "$OUT_LOG"
      git status --porcelain -- SESSION_STATE.md >> "$OUT_LOG"
      echo "$(stamp): its uncommitted edits would be committed under this run's message" >> "$OUT_LOG"
      "$REPO/scripts/alert-failure.sh" "$JOB" 1 \
        "SESSION_STATE.md was already dirty; see $OUT_LOG" || true
      exit 1
    fi
  fi

  if [ -f "$article" ]; then
    echo "$(stamp): removing a pre-existing $article so a stale draft cannot be published" >> "$OUT_LOG"
    rm -f "$article"
  fi
}

# ---------------------------------------------------------------------------
# Write the SESSION_STATE entry, commit the article and the entry together, push,
# and verify the push landed.
#
# The entry is written HERE, from the real gate results, and never by the agent.
# The agent is granted only the two read-only prose checkers (em-dashes,
# prepositions) so it can fix its own draft before finishing; every other gate is
# outside its allow-list, so an entry it authored could only assert a result it
# did not produce. Every claim in the entry below is a line from this log.
#
# **Except the SimpleBrain line, and the exception is deliberate.** The mirror
# runs after the entry has been written and committed, so at the moment the entry
# is written the runner has not yet observed whether it worked. The first version
# of this line asserted "SimpleBrain synced … committed and pushed"
# unconditionally, which made the entry predict rather than report — a claim of
# exactly the kind this function exists to prevent, in the one place the reader is
# told to trust. It was caught on 2026-10-07 by the SimpleBrain agent itself,
# which read the entry and noted that the step it described had not yet run. So
# the line states what the runner does, names where the outcome is, and asserts
# nothing it has not seen. The entry's wording therefore does not depend on where
# in the tail the mirror sits, which is what let its position change on 09NOV26
# (below) without touching a word of it.
#
# **The mirror moved ahead of the delivery check on 2026-11-09, and the reason is
# measured.** It used to be the runners' last step, after `publish_article`
# returned, which meant a settled delivery failure — `exit "$live_rc"` inside
# this function — skipped it. A vault copy does not depend on the deploy: it is
# made from a local file. Three instances in four days: on 06NOV26 the SITREP run
# failed delivery at 06:14 and the entry was mirrored by hand at 06:19; on 08NOV26
# the same failure left the edition unmirrored until the Monday vault-currency
# gate named it ~33 hours later; on 09NOV26 a hand-published essay skipped the
# manual flow entirely. So the mirror now runs immediately after the push is
# verified and before the delivery check, which is also where the entry's own
# sentence ("runs immediately after this push") already claimed it was.
#
# The delivery check (`scripts/verify-published.py`, added 2026-10-08) therefore
# runs last, and it is written in the same shape: it states what the runner does
# and names the log, so the entry never has to be corrected to match an outcome it
# could not have seen.
#
# `$3` is a file of extra `- **…**` bullet lines specific to the series; the
# standard frame is written once here rather than three times.
#
# The push is verified rather than assumed: `git push` exiting 0 after racing
# another push does not mean the commit landed, and a report that was written,
# committed, and never delivered looks exactly like success in the log.
# ---------------------------------------------------------------------------
publish_article() {
  local article="$1" title="$2" detail_file="$3"
  local wordcount entry_file

  wordcount="$(wc -w < "$article" | tr -d ' ')"
  entry_file="$(mktemp "${TMPDIR:-/tmp}/report-entry-XXXXXX")"
  {
    echo ""
    echo "### Maintenance — $(date '+%B %-d, %Y') — Published the ${JOB} report (automated)"
    echo ""
    echo "Auto-published by \`com.huffmanwrites.${JOB}\` after every gate passed."
    echo "- **Published** \`$article\` — \"$title\", $wordcount words whole-file. \`draft: false\`, \`featuredOnHome: true\`, the series hero plate."
    if [ -s "$detail_file" ]; then
      cat "$detail_file"
    fi
    echo "- **Verified by the runner before the push, not claimed by the writer.** Two builds OK (\`--gc --minify\` for what deploys, and \`--gc --minify --buildDrafts --destination <tmp>\` for the file just written — the production build excludes \`draft: true\` and so cannot see it); every gate OK, including the online link sweep (\`check-links.py --online --titles\`, which fetches each cited URL and compares the page title against the citation's own link text) and the frontmatter gate that requires \`draft: false\` and \`featuredOnHome: true\`. A failure in any of those aborts the push rather than publishing anyway."
    echo "- **Delivery is verified, not assumed.** After the push is confirmed the runner fetches the piece at its own URL and requires the page's own \`<title>\` to carry the article's \`title\` (\`scripts/verify-published.py\`, the rule \`sitrep-watchdog.py\` applies from the outside), retrying for a bounded window because a 404 is expected until the deploy lands. A settled absence then asks GitHub for a fresh build of the same commit (\`scripts/republish-pages.sh\`), because a waiting window cannot rescue a run that has stopped — on 08NOV26 one sat in its first step for nine and a half minutes — and looks again. A second settled absence, or a build that already failed, raises the shared alert and fails the run: the article is on \`main\` and no reader has it. The outcome is in \`$OUT_LOG\`."
    echo "- **SimpleBrain mirror** runs immediately after this push: raw copy, \`wiki/articles/\` entry, Recent Highlights line, archive move, committed and pushed. The runner verifies all five and alerts if any did not happen; the outcome is in \`$OUT_LOG\`."
    echo ""
    echo "---"
  } > "$entry_file"

  # Insert above the FIRST entry, whatever its prefix. The anchor used to be the
  # literal "### Maintenance —", which put every automated entry below the
  # hand-written ones: those carry Ops, Content, Models, Letters and other
  # prefixes, and the file is newest-first. Verified by assertion rather than
  # assumed: if the anchor moves, the insert fails loudly instead of writing the
  # entry in the wrong place.
  python3 - "$REPO/SESSION_STATE.md" "$entry_file" <<'PY'
import re, sys, pathlib
state = pathlib.Path(sys.argv[1])
entry = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")
text = state.read_text(encoding="utf-8")
m = re.search(r"^### ", text, re.M)
if not m:
    sys.exit("SESSION_STATE.md has no '### ' entry anchor; refusing to guess where the entry goes")
i = m.start()
state.write_text(text[:i] + entry.lstrip("\n") + "\n" + text[i:], encoding="utf-8")
PY
  rm -f "$entry_file"
  echo "$(stamp): SESSION_STATE entry inserted" >> "$OUT_LOG"

  # One commit, the article and its entry together. No follow-up commit, per the
  # one-commit-per-publish rule. `git add -A` is deliberately not used: a writer
  # that wandered outside its brief must not get the result into a published
  # commit.
  #
  # A series that legitimately writes something besides its article names those
  # paths in PUBLISH_EXTRA_PATHS (space-separated), and they are added by name
  # here — never by wildcard, which would carry a stray file. The Chief's market
  # chart was the first, staged by its runner before this call; the docket job's
  # `scripts/check-docket.py` `known`-map growth is the second, and it MUST ride
  # along or the registry's memory is lost every week. Naming a series' asset
  # path literally in this shared file was a mistake once recorded: it would
  # have staged the Chiefs chart inside a Senate or docket publish commit. The
  # variable keeps that separation — each runner supplies its own.
  if ! git add "$article" SESSION_STATE.md ${PUBLISH_EXTRA_PATHS:-}; then
    echo "$(stamp): git add failed; nothing was committed" >> "$OUT_LOG"
    "$REPO/scripts/alert-failure.sh" "$JOB" 1 "git add failed; see $OUT_LOG" || true
    exit 1
  fi
  if ! git commit -q -m "Publish: $title" \
      -m "Automated weekly report (com.huffmanwrites.$JOB).

Verified by the runner before the push: two builds and every content gate, all
of which must pass or the run aborts. SESSION_STATE entry written by the runner
from those results." >> "$OUT_LOG" 2>> "$ERR_LOG"; then
    echo "$(stamp): git commit failed; nothing was pushed" >> "$OUT_LOG"
    "$REPO/scripts/alert-failure.sh" "$JOB" 1 "git commit failed; see $ERR_LOG" || true
    exit 1
  fi
  echo "$(stamp): committed $title" >> "$OUT_LOG"

  local push_rc=0
  git push >> "$OUT_LOG" 2>> "$ERR_LOG" || push_rc=$?
  if [ "$push_rc" -ne 0 ]; then
    echo "$(stamp): push FAILED (exit $push_rc)" >> "$OUT_LOG"
    # A hand-run publish is an INTERACTIVE push, so `scripts/hooks/pre-push` runs
    # the gate suite and can refuse it before anything reaches origin. That is a
    # different failure from a push that did not land, and it leaves a "Publish:"
    # commit made and unpushed: a reader told only "push failed" would go looking
    # at the remote. The hook writes to stderr, so the cause is in the err log.
    local detail="push failed; see $OUT_LOG"
    if grep -q 'pre-push: running the gate suite' "$ERR_LOG" 2>/dev/null; then
      detail="the pre-push hook refused this push: the gate suite failed. The Publish: commit is made and unpushed — fix the suite, then push by hand. See $ERR_LOG"
    fi
    "$REPO/scripts/alert-failure.sh" "$JOB" "$push_rc" "$detail" || true
    exit "$push_rc"
  fi

  git fetch -q origin main 2>> "$ERR_LOG" || true
  local local_sha remote_sha
  local_sha="$(git rev-parse HEAD)"
  remote_sha="$(git rev-parse origin/main 2>/dev/null || echo none)"
  if [ "$local_sha" != "$remote_sha" ]; then
    echo "$(stamp): push reported success but origin/main is $remote_sha, not $local_sha" >> "$OUT_LOG"
    "$REPO/scripts/alert-failure.sh" "$JOB" 1 \
      "push did not land; origin/main is $remote_sha" || true
    exit 1
  fi
  echo "$(stamp): push verified — origin/main is $local_sha" >> "$OUT_LOG"

  # The mirror runs HERE, before the delivery check, and on 2026-11-09 that
  # ordering became load-bearing. A vault copy is made from a local file and does
  # not depend on the deploy, so a slow or stalled Pages build must not be able to
  # cost it. It could before: the delivery check `exit`s on a settled absence, and
  # the mirror used to be the runner's last step, after this function returned. On
  # 06NOV26 the entry was mirrored by hand six minutes after that exit; on 08NOV26
  # nothing mirrored it for ~33 hours until the Monday vault-currency gate named
  # the file. The mirror alerts and returns its own verdict, and `|| true` keeps
  # that verdict out of this function's exit status: the delivery check below is
  # what fails a publish, and a vault that missed a piece must never turn a live,
  # correct article into a failed one. A hand run wants the opposite, which is why
  # `scripts/mirror-post.sh` reads the exit code this line discards.
  publish_simplebrain "$article" "${SIMPLEBRAIN_ROOT:-$HOME/SimpleBrain}" || true

  # The push landed; that is not the same as delivered. `git push` reaching
  # origin says the commit is on `main` and says nothing about whether the Pages
  # workflow built it, and on 2026-10-08 three consecutive runs reached `main`
  # while no deploy landed for a day. So the piece is fetched at its OWN URL and
  # the page's own `<title>` must carry the article's title: the rule
  # scripts/sitrep-watchdog.py applies from the outside, applied here in the run
  # that published it. A 404 is expected until the deploy lands, so the checker
  # retries for a bounded window before it calls an absence settled.
  #
  # A settled absence alerts and fails the run. The article is on `main` and no
  # reader has it, which is not a log line; the mirror is skipped the way it
  # would be for any other abort in the tail. `exit "$live_rc"` keeps the
  # checker's vocabulary (1 absent, 3 unconfirmed) in the runner's exit code.
  #
  # ONE RE-DISPATCH BEFORE THE ALERT, added 08NOV26. Six minutes covers a deploy
  # that is queued; it cannot cover a run that has stopped, and that morning the
  # build sat inside its first step for nine and a half minutes while the
  # edition was 404. So a settled absence asks GitHub for a fresh build of this
  # commit and looks again — the workflow's concurrency group cancels the
  # stalled run and starts another. `scripts/republish-pages.sh` refuses to
  # retry a build that FAILED, because the same commit fails the same way and
  # naming the failure is the more useful answer; that case alerts at once.
  local live_out live_rc=0
  live_out="$(python3 "$REPO/scripts/verify-published.py" --article "$article" 2>>"$ERR_LOG")" || live_rc=$?
  printf '%s\n' "$live_out" >> "$OUT_LOG"
  if [ "$live_rc" -ne 0 ]; then
    echo "$(stamp): live verification FAILED (exit $live_rc) after the first window" >> "$OUT_LOG"
    local retry_out retry_rc=0
    retry_out="$(bash "$REPO/scripts/republish-pages.sh" "$local_sha" 2>>"$ERR_LOG")" || retry_rc=$?
    echo "$(stamp): re-dispatch — $retry_out" >> "$OUT_LOG"
    if [ "$retry_rc" -eq 0 ]; then
      live_rc=0
      live_out="$(python3 "$REPO/scripts/verify-published.py" --article "$article" 2>>"$ERR_LOG")" || live_rc=$?
      printf '%s\n' "$live_out" >> "$OUT_LOG"
      if [ "$live_rc" -eq 0 ]; then
        echo "$(stamp): live verification OK after a re-dispatched build — the site carries the article" >> "$OUT_LOG"
        return 0
      fi
      echo "$(stamp): live verification FAILED again (exit $live_rc) after the re-dispatch" >> "$OUT_LOG"
    fi
    "$REPO/scripts/alert-failure.sh" "$JOB" "$live_rc" \
      "published to main but not served: ${live_out#verify-published: } — $retry_out" || true
    exit "$live_rc"
  fi
  echo "$(stamp): live verification OK — the site serves the article" >> "$OUT_LOG"
}

# ---------------------------------------------------------------------------
# SimpleBrain mirror, per the post-commit flow in CLAUDE.md. Run as a second
# agent session because the translate step is generative (the wiki entry is a
# condensation, not a copy), and then VERIFIED here rather than taken on trust:
# the wiki file must exist, the raw file must have moved to the archive, the
# highlights line must be present, and the tree must be clean and level with its
# remote.
#
# $1 article (path relative to REPO) · $2 SimpleBrain root
#
# The content subdirectory is DERIVED from the article path rather than passed,
# on 2026-11-09 and for one reason: the mirror is now called from
# `publish_article`, so a third argument would have had to be threaded through
# every caller and kept in step with a path they already state. Every series here
# publishes to `content/posts/<section>/<name>.md`, so the second-to-last path
# component is the section the raw copy belongs under. A path of any other shape
# is refused with a sentence rather than being mirrored somewhere invented.
#
# A SimpleBrain failure does NOT fail the site publish: the article is already
# live and correct, and this is the secondary mirror. It is alerted so it is
# visible rather than silent.
# ---------------------------------------------------------------------------
publish_simplebrain() {
  local article="$1" sb="$2"
  local subdir slug sb_rc sb_fail=0

  slug="$(basename "$article" .md)"
  case "$article" in
    content/posts/*/*.md) subdir="$(basename "$(dirname "$article")")" ;;
    *)
      echo "$(stamp): SimpleBrain FAILED — '$article' is not content/posts/<section>/<name>.md, so the mirror cannot say where the raw copy belongs" >> "$OUT_LOG"
      "$REPO/scripts/alert-failure.sh" "$JOB" 1 \
        "SimpleBrain sync skipped: '$article' is not content/posts/<section>/<name>.md. The site publish stands." || true
      return 1
      ;;
  esac

  if report_skip_simplebrain; then
    echo "$(stamp): SimpleBrain sync skipped (REPORT_SKIP_SIMPLEBRAIN=1)" >> "$OUT_LOG"
    return 0
  fi

  # What was already lying untracked in the vault before this run. A stray plate
  # from an earlier session is not this mirror's defect: on 21NOV26 four of them
  # (plates 153 and 159) failed a mirror that had committed everything it wrote,
  # and the banner said the sync was incomplete about a vault the run had done
  # its work in. The baseline is what makes the clean-tree check mean "this run
  # left something behind" rather than "the vault is dirty".
  local sb_baseline
  sb_baseline="$(mktemp "${TMPDIR:-/tmp}/sb-untracked-XXXXXX")"
  git -C "$sb" status --porcelain --untracked-files=all \
    | sed -n 's/^?? //p' | sort > "$sb_baseline"

  # Two mirror paths, one verdict (below). The deterministic one is the default:
  # for a published article every step is mechanical, and the model spent about
  # thirty seconds a piece to produce the same five artefacts, one of which it
  # reliably forgot to stage (24NOV26, the archived raw copy). An entry that
  # already exists is the case that is not mechanical — a merge rather than an
  # overwrite — so that is the one that keeps the session.
  sb_rc=0
  if [ -f "$sb/wiki/articles/$slug.md" ] || [ "${MIRROR_MODEL:-0}" = "1" ]; then
    mkdir -p "$sb/raw/content/posts/$subdir"
    cp "$REPO/$article" "$sb/raw/content/posts/$subdir/"

    local sb_prompt
    sb_prompt="Read $sb/translate.md and follow it, then follow the post-commit SimpleBrain flow in $REPO/CLAUDE.md. The raw file is $sb/raw/content/posts/$subdir/$slug.md. Write the translated entry to $sb/wiki/articles/$slug.md, add a [$slug](articles/$slug.md) line to the Recent Highlights section of $sb/wiki/index.md (prune the oldest highlight if the list grows past 7), move the raw file to $sb/archive/ and git add that archived copy into the same commit (archive/ is tracked and the raw copy is gitignored, so the move alone leaves it untracked), then commit the SimpleBrain repo. Do not push; the runner pushes."
    # Resolve model auth here rather than trusting the caller's environment: a
    # hand-run recovery does not bind ANTHROPIC_API_KEY, and without it this
    # session falls back to a dead OAuth token (2026-10-06, 2026-10-11).
    report_model_env
    # The vault is the agent's second project directory, so it needs its own
    # path-scoped rules: `--add-dir` grants access, not permission, and a bare
    # `Read` here would reach every file the user owns. It is deliberately not
    # `Read(/${sb}/**)`: that vault keeps credentials in `.secrets/`, and a mirror
    # has no business reading them. Four trees and the translate brief are the
    # whole of what this flow touches. `${sb}` already begins with `/`, so
    # `/${sb}` is the `//`-rooted form the rule grammar uses for an absolute path.
    sb_allow="Read(/${sb}/raw/**),Read(/${sb}/wiki/**),Read(/${sb}/archive/**),Read(/${sb}/translate.md),Grep(/${sb}/raw/**),Grep(/${sb}/wiki/**),Glob(/${sb}/raw/**),Glob(/${sb}/wiki/**)"
    claude -p "$sb_prompt" \
      -n "$JOB-simplebrain-$(date '+%Y-%m-%d')" \
      --permission-mode acceptEdits \
      --add-dir "$sb" \
      --allowedTools "Read(./**),Read(//tmp/**),Read(//private/tmp/**),Read(//var/folders/**),Read(//private/var/folders/**),Write(/${sb}/wiki/**),Edit(/${sb}/wiki/**),Write(/${sb}/archive/**),Write(/${sb}/raw/**),Glob(./**),Grep(./**),$sb_allow,Bash(mkdir *),Bash(mv $sb/raw/*),Bash(mv $sb/wiki/*),Bash(git -C $sb status *),Bash(git -C $sb diff *),Bash(git -C $sb log *),Bash(git -C $sb show *),Bash(git -C $sb add *),Bash(git -C $sb commit *),Bash(git -C $sb mv *),Bash(git -C $sb rev-parse *),Bash(git -C $sb ls-files *),Bash(diff $sb/raw/*),Bash(cmp *)" \
      >> "$OUT_LOG" 2>> "$ERR_LOG" || sb_rc=$?
    echo "$(stamp): SimpleBrain translate finished (exit $sb_rc)" >> "$OUT_LOG"
  else
    # `--no-guards`: this tail has just committed, pushed and verified the piece,
    # so the tracked/clean/pushed checks would only re-fetch a remote for an
    # answer it already holds.
    python3 "$REPO/scripts/mirror-article.py" --file "$article" --vault "$sb" \
      --no-guards >> "$OUT_LOG" 2>> "$ERR_LOG" || sb_rc=$?
    echo "$(stamp): SimpleBrain deterministic mirror finished (exit $sb_rc)" >> "$OUT_LOG"
  fi

  [ -f "$sb/wiki/articles/$slug.md" ] \
    || { echo "$(stamp): SimpleBrain FAILED — no wiki entry written" >> "$OUT_LOG"; sb_fail=1; }
  [ -f "$sb/raw/content/posts/$subdir/$slug.md" ] \
    && { echo "$(stamp): SimpleBrain FAILED — the raw file is still in raw/" >> "$OUT_LOG"; sb_fail=1; }
  [ -f "$sb/archive/$slug.md" ] \
    || { echo "$(stamp): SimpleBrain FAILED — no archived raw copy" >> "$OUT_LOG"; sb_fail=1; }
  grep -q "articles/$slug" "$sb/wiki/index.md" \
    || { echo "$(stamp): SimpleBrain FAILED — no Recent Highlights line" >> "$OUT_LOG"; sb_fail=1; }

  # The archive move is the step the agent reliably describes and does not always
  # stage: archive/ is tracked and the raw file is gitignored, so moving it
  # creates an untracked file rather than a rename. On 24NOV26 the bond
  # ninety-days piece was moved and committed without it, and this check failed a
  # mirror that had done its work; the copy was staged by hand a minute later.
  # The staging is therefore done here, deterministically, and the prompt asks
  # for it first so the agent's own commit normally carries it.
  if [ -f "$sb/archive/$slug.md" ] \
     && ! git -C "$sb" ls-files --error-unmatch "archive/$slug.md" >/dev/null 2>&1; then
    if git -C "$sb" add -- "archive/$slug.md" >> "$OUT_LOG" 2>> "$ERR_LOG" \
       && git -C "$sb" commit -q -m "wiki: archive the $slug raw piece" -- "archive/$slug.md" >> "$OUT_LOG" 2>> "$ERR_LOG"; then
      echo "$(stamp): staged the archived raw copy the translate step left untracked" >> "$OUT_LOG"
    else
      echo "$(stamp): SimpleBrain FAILED — could not stage archive/$slug.md" >> "$OUT_LOG"
      sb_fail=1
    fi
  fi

  # Tracked edits the agent did not commit are this run's failure; an untracked
  # path that was not there before it ran is too; a path that was already there
  # is noted and left alone.
  local sb_tracked sb_now sb_fresh sb_stale
  sb_tracked="$(git -C "$sb" status --porcelain --untracked-files=no)"
  sb_now="$(mktemp "${TMPDIR:-/tmp}/sb-untracked-XXXXXX")"
  git -C "$sb" status --porcelain --untracked-files=all \
    | sed -n 's/^?? //p' | sort > "$sb_now"
  sb_fresh="$(comm -13 "$sb_baseline" "$sb_now")"
  sb_stale="$(comm -12 "$sb_baseline" "$sb_now")"
  rm -f "$sb_baseline" "$sb_now"
  if [ -n "$sb_tracked" ]; then
    echo "$(stamp): SimpleBrain FAILED — uncommitted changes left behind:" >> "$OUT_LOG"
    printf '%s\n' "$sb_tracked" >> "$OUT_LOG"
    sb_fail=1
  fi
  if [ -n "$sb_fresh" ]; then
    echo "$(stamp): SimpleBrain FAILED — this run left untracked files behind:" >> "$OUT_LOG"
    printf '%s\n' "$sb_fresh" >> "$OUT_LOG"
    sb_fail=1
  fi
  if [ -n "$sb_stale" ]; then
    echo "$(stamp): NOTE — untracked in the vault before this run, left alone (not a failure):" >> "$OUT_LOG"
    printf '%s\n' "$sb_stale" >> "$OUT_LOG"
  fi

  if [ "$sb_fail" -eq 0 ]; then
    local sb_push_rc=0
    git -C "$sb" push >> "$OUT_LOG" 2>> "$ERR_LOG" || sb_push_rc=$?
    if [ "$sb_push_rc" -ne 0 ]; then
      echo "$(stamp): SimpleBrain push failed (exit $sb_push_rc)" >> "$OUT_LOG"
      sb_fail=1
    else
      echo "$(stamp): SimpleBrain pushed" >> "$OUT_LOG"
    fi
  fi

  if [ "$sb_fail" -ne 0 ]; then
    echo "$(stamp): SimpleBrain sync incomplete — the site publish stands" >> "$OUT_LOG"
    "$REPO/scripts/alert-failure.sh" "$JOB" 1 \
      "SimpleBrain sync incomplete; the site publish succeeded. See $OUT_LOG" || true
  fi
  # The verdict is RETURNED, not swallowed. The publishing tail calls this with
  # `|| true` because the site publish stands either way, while a hand-run
  # `scripts/mirror-post.sh` needs a nonzero exit or it reports success on a vault
  # that never received the piece. Both callers, one meaning.
  return "$sb_fail"
}

# ---------------------------------------------------------------------------
# One line of an article, shortened for the SESSION_STATE entry.
#
# `gist_line <file> <grep-pattern> [limit]` prints the first line matching the
# pattern, cut to at most `limit` characters (default 300) and ending at its last
# sentence mark rather than mid-word. Added 24NOV26: the Chiefs entry quoted the
# piece's framing sentence as "…a division Den", because a bare `cut -c1-300`
# has no idea where a sentence ends. A hard cut is still used when the window
# holds no sentence mark at all, so a line without punctuation is shortened
# rather than dropped.
# ---------------------------------------------------------------------------
gist_line() {
  local file="$1" pattern="$2" limit="${3:-300}" line tail
  line="$(grep -m1 "$pattern" "$file" 2>/dev/null | cut -c1-"$limit" || true)"
  if [ "${#line}" -eq "$limit" ]; then
    tail="${line##*[.!?]}"
    if [ "${#tail}" -lt "${#line}" ]; then
      line="${line%"$tail"}"
    fi
  fi
  printf '%s' "$line"
}

# ---------------------------------------------------------------------------
# The dry-run stop. Called after verification and before publish_article, so a
# dry run exercises everything except the parts that touch git.
# ---------------------------------------------------------------------------
publish_dry_run_stop() {
  local article="$1"
  if ! report_dry_run; then
    return 1
  fi
  echo "$(stamp): DRY RUN — stopping before the commit. Nothing was published." >> "$OUT_LOG"
  echo "$(stamp): DRY RUN — would commit $article and SESSION_STATE.md, then push." >> "$OUT_LOG"
  echo "$(stamp): DRY RUN — article left uncommitted for review: $article" >> "$OUT_LOG"
  echo "DRY RUN complete: $article passed both builds and every gate; not committed."
  return 0
}
