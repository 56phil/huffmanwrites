# Skill: Stoic Saturday Digest

The weekly newsletter: a Stoic epigraph, a reflection at its center, the week's
news read through it, a practice for the reader, and a roundup of this site's
report series. Drafted into `pending/`, sent through SendFox, then mirrored to
`content/posts/digests/`. **The draft is untracked** (`.gitignore` ignores
`pending/*.md` and keeps only `TEMPLATE.md`), so writing and sending one owes no
commit; only the page and its hero are source.

Unlike the weekly reports, **this file is not published by a runner.** Philip reads and
edits it before it sends, so nothing here commits or pushes on your behalf.

## Cadence, section, and file naming

- **Written on Friday afternoon; sent on Saturday at 06:00 CT.** Philip,
  2026-11-05: "Preparation of the newsletter shall be done Friday afternoons."
  Friday afternoon is when the letter is written: the epigraph chosen and verified,
  the reflection supplied, the week's items assembled, the reports roundup
  summarized and linked, the Practice placed, and the draft left in `pending/`.
  Saturday owns only the release and the send. **A Friday that ends without a
  draft in `pending/` is the failure this bullet exists to name**, and since
  15DEC26 the draft has an owner: `com.huffmanwrites.digest-assembly` runs
  Friday 15:30, builds the letter around the reflection, and leaves it in
  `pending/` for review. `digest-draft-watch` at 18:00 names a letter that never
  appeared, and `digest-release` at 05:53 releases whichever page exists. (The
  slot is not new: the retired `digest-prep` job held Friday 16:00 for the
  2026-10-24 issue. What changed on 2026-11-05 is that the window is the
  process, run by hand or by an agent, rather than a one-shot script.) **Since
  14DEC26 the reflection is drafted on Thursday afternoon** by
  `com.huffmanwrites.digest-reflection`, into
  `pending/<Saturday>-reflection.md`; Friday's assembly builds the letter
  around it, and Philip's review is unchanged.
- Written each **Saturday** to reach readers at **06:00 CT**. The embargo lifts at
  **05:53 CT**, the page is dated `<Saturday>T05:53:00-05:00>`, and because Hugo builds
  with `buildFuture: false` it appears only in a deploy that runs *after* that minute —
  dating the file does not by itself publish it.
- **05:53 is derived, not chosen.** Measured on this repo: a `workflow_dispatch` reaches
  "deploy complete" in **64–86 s**, and Pages then serves the artifact a few seconds to
  a minute later, so the page is live ~2–3 minutes after the trigger and the verifier
  has a further few minutes of retries. Three minutes of that is the arithmetic; the
  rest is margin. **A letter stamped 06:00 cannot be live at 06:00** — the build that
  would contain it cannot start before 06:00, so a 06:00 stamp under this plist
  releases nothing until the next push, and `digest-release.py` prints a note saying so.
  The two hours are one decision: move the lift and the send together, or the page and
  the email separate again.
- **The page is released by its own job, at 05:53 CT, and not by another article's
  push.** `com.huffmanwrites.digest-release` (Saturdays 05:53) dispatches
  `.github/workflows/hugo.yml` and then requires the page to answer with its own
  title, which is what puts it live at ~05:56. Until 2026-10-31 the release came from
  whatever push happened next, and the only push that lands between midnight and a
  06:00 send is the daily SITREP — so the letter's URL depended on a different
  article's job, and a SITREP abort left the letter 404 while its campaign was
  already scheduled. The two publications are independent now: the SITREP's push
  still releases the page as a side effect when it runs, and the job covers the case
  where it does not.
- **The `0 11 * * *` cron is not the trigger.** It exists for this hour, but GitHub
  delays scheduled workflows — measured on this repo, they run **~4 hours late** (the
  four crons fire around 09:2x, 15:0x, 16:0x and 17:1x UTC, not at the top of their
  hour), and on 2026-10-17 the 11:00Z fire did not run at all. A cron cannot serve a
  06:00 send, which is why the release is a dispatch from a launchd job where the
  clock is knowable.
- **The page is live by ~05:56 CT, and the campaign is scheduled for 06:00.** The
  send is four minutes behind the embargo, which is the whole of the margin: an email
  that arrives at 06:00 and links a page that is still deploying is the failure this
  note prevents (measured 2026-10-17 — the newsletter reached an inbox while the page
  was absent). A hand send still confirms the URL first, because the verifier's retries
  can run past 06:00 on a slow deploy, and then the send is early, not the page.
- Draft in `pending/` (`pending/TEMPLATE.md` is the shape); published page in
  `content/posts/digests/`. Slug `stoic-saturday-<phrase>.md`, lowercase and hyphenated,
  from the title's phrase; title `Stoic Saturday: <Phrase>`.

## The Thursday reflection job

`com.huffmanwrites.digest-reflection` fires **Thursday 14:00 CT** and drafts the
reflection — the letter's centre — into `pending/<Saturday>-reflection.md`. Philip,
14DEC26: "Schedule the reflection for Thursday afternoon."

- **What it writes, and what it does not.** The file holds one epigraph with its
  attribution and link, then the prose: at least 250 words in at least three
  paragraphs, arguing one thing the week produced (600 words is the goal, not a
  ceiling). It does not write the news
  items, the reports roundup or The Practice; Friday's assembly does those around
  it. Nothing here publishes, commits or sends — `pending/` is gitignored, and
  `digest-release` still owns the page and the 06:00 send.
- **Where the subject comes from.** The model cannot know what Philip is thinking
  about, so the brief points it at the week this site published — the seven
  SITREPs and the week's essays — and asks for one idea found there. A review can
  accept, replace or rewrite that subject; it cannot have been produced by
  guessing at his week.
- **The epigraph is gated.** `check-quotes.py --online --file` must pass, so the
  wording exists on the linked page and a translated author names a translator.
  An epigraph that cannot be linked is not an epigraph; the brief says to drop the
  quotation marks and attribute the idea in prose instead.
- **Gates before the review:** `--validate` (word floor, three paragraphs, a
  blockquote, an attribution line carrying a link and a year), `check-emdashes`,
  `check-prepositions`, and the online quotation check. A red gate leaves the
  draft in `pending/` and alerts.
- **Smoke:** `DIGEST_REFLECTION_SMOKE=1` and `DIGEST_REFLECTION_TODAY=YYYY-MM-DD`;
  `DIGEST_REFLECTION_LOG_DIR` and `…_ALERT` keep a rehearsal out of the real log.
- **Run it by hand:**
  `DIGEST_REFLECTION_TODAY=2026-12-17 scripts/digest-reflection-runner.sh`. Log:
  `~/Library/Logs/digest-reflection.out.log`.

## The Friday assembly job

`com.huffmanwrites.digest-assembly` fires **Friday 15:30 CT** and assembles the
letter in `pending/<Saturday>.md`, around the reflection Thursday drafted.
Philip, 15DEC26: schedule Friday's assembly for 15:30.

- **What it writes.** The letter, as one draft: the reflection file's epigraph
  and prose copied verbatim, the week's items drawn from the posts this site
  published in the seven days before (the prompt lists them; the writer reads
  them rather than recalling them), the reports roundup with each series' newest
  installment fetched before it is linked, The Practice, the sign-off, the
  sources, and the hero fields from Thursday's plate. It does not publish,
  commit or send.
- **The plate comes from Thursday.** `digest-reflection` makes it from the
  reflection's subject and leaves `pending/<Saturday>-plate.txt` naming the four
  hero fields; the assembler copies them and generates nothing. A letter whose
  plate is missing at assembly time is the one case where the brief falls back to
  generating, because a letter cannot ship without a hero.
- **It refuses to assemble without a reflection.** Exit 4 and an alert, because
  a letter built without its centre is the 2026-10-10 failure over again. It also
  leaves an existing letter alone (exit 5).
- **Gates before the review:** shape (`digest-assembly.py --validate`: the
  frontmatter fields, the 05:53 stamp, the four required sections, a hero that
  names a real file, the attribution, a word floor), both prose rules,
  `check-quotes --online`, `check-links --online --titles`, and the hero-path
  check. A red gate leaves the draft in `pending/` and alerts.
- **Run it by hand:**
  `DIGEST_ASSEMBLY_TODAY=2026-12-18 scripts/digest-assembly-runner.sh`. Log:
  `~/Library/Logs/digest-assembly.out.log`.
- **Smoke:** `DIGEST_ASSEMBLY_SMOKE=1` replies `SMOKE-OK` instead of writing;
  `DIGEST_ASSEMBLY_TODAY` pins the clock; `…_LOG_DIR` and `…_ALERT` keep a
  rehearsal out of the real log.

## The release job

`com.huffmanwrites.digest-release` — plist in `scripts/`, installed to
`~/Library/LaunchAgents/`, invoked through `scripts/digest-release-runner.sh`,
which calls `scripts/digest-release.py`. Fires **Saturdays 05:53 CT**, the embargo
hour held in the module as `LIFT` and in the plist as `Hour`/`Minute` — one fact in two
files, and `TestDigestRelease` fails when they disagree; wiring pinned
by `TestDigestRelease` in `scripts/test_gates.py`, and the log is
`~/Library/Logs/digest-release.out.log`.

It reads `content/posts/digests/` for a letter whose date falls on today in Central
time, and:

- **no letter today** → exit 0, one log line. Weekly and conditional, so an absent
  letter is not a failure; a non-zero exit there would alert every Saturday about
  something no reader can act on.
- **a letter whose hour has not arrived** → exit 0. Firing early would dispatch a
  build that cannot contain the page and then fail its own check.
- **a letter stamped later than `LIFT`** → still released at its own hour, with a note
  in the log saying the embargo lifts at 05:53 and the send is at 06:00. The letter's
  stamp is the contract, so the run does not override it; the note exists because a
  06:00 stamp under a 05:53 plist cannot land the page before the campaign.
- **the URL already answers 200** → exit 0, no dispatch. launchd fires a missed job
  on wake, so a second run around the same morning is normal and must not deploy
  twice.
- **otherwise** → dispatch `hugo.yml`, then run `scripts/verify-published.py`, which
  requires the page's own `<title>` to carry the letter's title. The run fails if the
  page never answers; fire-and-forget would read a broken deploy as a released page.

Exercise it without touching anything:
`python3 scripts/digest-release.py --date 2026-10-31 --now 2026-10-31T05:53:30 --dry-run`.
`--section` points it at a fixture directory, which is how the tests run it.

**`scripts/digest-prep.sh` was retired on 2026-10-31.** It was written for one letter
(the 2026-10-24 issue), carried that letter's title and dates in its prose, and
installed a one-shot launchd job that was supposed to remove itself; the installed
copy survived its run and failed every Friday afterwards, alerting on a draft that had
since been archived. Preparing a letter is now the steps in this file, run by hand or
by an agent: the Friday SITREP item, the gates, two builds, the page and hero in one
commit, and the release left to the job above. Its `~/Library/Logs/digest-prep.*`
files were removed on 2026-11-05, because a session reading the log directory for
live jobs found a Friday 16:00 stamp from a script that no longer exists and
reported a scheduled job that was not there.

## Frontmatter

```yaml
---
title: "Stoic Saturday: <Phrase>"
description: "One or two sentences naming the week's developments and the Stoic line that sorts them."
date: <Saturday 05:53 CT, ISO 8601>
lastmod: <when the draft was finished; may precede date>
author: Philip Huffman
sendfox_subject: "Stoic Saturday: <Phrase>"
tags:
  - weekly-digest
  - stoicism
hero_desktop: "img/articles/NN-slug_16x9.webp"
hero_mobile: "img/articles/NN-slug_4x5.webp"
hero_alt: "<a sentence describing the plate>"
hero_caption: "<the line the plate earns>"
draft: false
featuredOnHome: true
---
```

- **`sendfox_subject`** is the inbox line, `title` the page line; a missing field sends a
  blank subject.
- **A chosen title lives in `pending/<Saturday>-title.txt`**, one line, read by
  `scripts/digest-assembly.py`: when that file exists the assembly copies the phrase
  into `title` and `sendfox_subject` rather than inventing one, and `--validate`
  refuses a letter that carries a different phrase. Philip chose 02JAN27's phrase
  this way on 26DEC26, so the line in the inbox is his and not the writer's.
- **`featuredOnHome: true`** is required: the home feed fills its Recent Posts from flagged
  posts and more than five carry the flag, so an unflagged post reaches no reader from the
  home page. `scripts/check-series-posts.py` covers the recurring series.
- **`lastmod`** on every post; `scripts/check-content-frontmatter.py` fails a post without it, and
  also requires `sort_key` on every summary. `scripts/check-report-frontmatter.py --corpus` reads
  series installments the way a publisher would.
- **Hero fields.** Each digest gets its own plate, since the image carries the week's theme;
  the report series instead reuse one fixed plate. New heroes must be **WebP** named
  `[NN]-[slug]_16x9.webp` and `[NN]-[slug]_4x5.webp` (see `skills/hero-image-workflow.md`).
  Since 23DEC26 the plate is made by Thursday's `digest-reflection` and named in
  `pending/<Saturday>-plate.txt`, so Friday's writing starts with the four values
  in hand; `digest-assembly.py --verify-plate` checks that the files exist, are
  WebP and that the caption is not the alt text repeated.
  `scripts/check-hero-paths.py` fails a path that names no file.

## The reflection

**The letter's central component**, established 2026-10-10. Every Stoic Saturday carries a
reflection of **no fewer than three well-written paragraphs**. The letter is built around it;
the week's items support it rather than the other way around.

- **Where it sits.** Immediately after the epigraph, near the top of the letter, under the
  bold heading **The reflection**. The week's items follow it.
- **What it is.** A sustained piece of thinking, not a summary of the items. It names the
  meaning the week carries and turns it over: what the pattern is, what the Stoic line above
  it actually says and refuses to say, and what it asks of the reader. The items below supply
  the facts; the reflection supplies the reading of them.
- **The epigraph serves the reflection.** Choose the line above it for the reflection, not the
  reflection for the line: the epigraph is the one that sorts what the reflection argues.
- **Three paragraphs is the floor, not the target.** A reflection that restates the items in
  shorter words is not a reflection. It has to take a position and hold it.

Where a letter shipped without one, the fix is to write it and amend the published page —
the email cannot be recalled, but the site's copy is the record a reader returns to. The
2026-10-10 letter ("The Thing Not Done") went out without a reflection and was amended the
same morning.

**Not mechanically gated.** Length has a floor, but whether the reflection is *well written*
and truly central is a judgment, and it is the one the reader is owed. The gates named below
cover the rest.

## The weekly-reports roundup

A **standing structural element**, added 2026-10-03, under the heading **The weekly
reports**. For **each publishing series**, write a sentence or two on the **most recent
published installment** and link that installment's full report. Each source file is the
same slug under the matching section (`content/posts/essays/senate-race-report-<DATE>.md`,
and so on).

The six series and the URL each installment resolves to (`<DATE>` is `YYYY-MM-DD`):

- Senate Race Report: `/posts/essays/senate-race-report-<DATE>/`
- Docket Report: `/posts/essays/docket-report-<DATE>/`
- Bond Ninety-Days: `/posts/investing/bond-market-ninety-days-<DATE>/`
- S&P Ninety-Days: `/posts/investing/sp500-next-ninety-days-<DATE>/`
- Chiefs Report: `/posts/sports/chiefs-report-<DATE>/`
- Global SITREP: `/posts/sitrep/sitrep-<DATE>/`

Three rules:

- **A summary states what the installment found**, not the cadence. The roundup reports the
  reports rather than advertising them.
- **Every summary names a report that exists.** Fetch the URL and confirm it resolves before
  you write it in. Where a series has not yet published its first installment, say so rather
  than linking a page that does not exist.
- **The link is written only after the page has been retrieved.** Those shapes are the
  pattern the files take; they are not a licence to construct a URL from the calendar.

**The Repair Plan is excluded.** It is a quarterly working document for a future
administration, not a reader-facing report, and it does not appear in the roundup.

## Writing rules

Tone: personal stakes + historical context + contemporary urgency. Not yelling, not
lecturing. Think *with* the reader. Structure: the epigraph; **the reflection** (the central
component, no fewer than three paragraphs, immediately after the epigraph); the week's items
with bold lead-ins; **The weekly reports**; **The Practice**; the sign-off ("See you next
Saturday. — Phil"); the sources line; the `## Sources` list; and the closing attribution
`*PRH | [huffmanwrites.org](https://www.huffmanwrites.org) | © Philip Huffman*`.

These rules are enforced, and each names its gate.

- **Never end a sentence with a preposition.** House rule, 2026-09-25, covering the body
  prose and the frontmatter display fields (`title`, `description`, `hero_caption`). Check
  with `python3 scripts/check-prepositions.py --file <path>`; the ratchet is `--check`.
- **Em-dash limit: no more than 3** in the prose you write. Two categories are exempt,
  because they are not your prose: a dash **inside quotation marks**, and a dash standing as
  a **date or numeric range**. Count with `python3 scripts/check-emdashes.py --file <path>`;
  `--check` fails a file whose count grows.
- **A quotation from a translated work names the translator, the translation, and the
  year.** The Stoic epigraph is the case this catches: write `Author, *Work*, §N (trans.
  Name, Year)`, never a bare reference that hides the translation.
  `scripts/check-quotes.py` fails an epigraph that names no translator or carries no
  URL-bearing line.
- **Every direct quotation carries a resolvable source link** in the piece's apparatus (the
  `## Sources` list), pointing at the translation, edition, or passage containing the quoted
  wording rather than a landing page or an article *about* the work. With no linkable
  rendering, drop the quotation marks and attribute the idea in prose.
- **Never construct a URL. Fetch it, or do not cite it.** A constructed URL can return 200
  and serve an unrelated page. `scripts/check-links.py --check` rejects placeholder and
  blocklisted URLs in CI; `scripts/check-links.py --online --titles` fetches each citation
  and compares the page's own title against your link text, the only check here that can
  catch a link pointing at the wrong page.
- **The link text must be the thing cited**, never a placeholder such as `text`, `here`, or
  `link`. `python3 scripts/check-report-frontmatter.py --anchors-corpus` fails any published
  post that uses one, and it runs in CI.

## The send flow

- **Token:** the SendFox key is the login keychain item `huffmanwrites-sendfox`, with
  `~/.secrets` (`SENDFOX_CLIENT_SECRET`) as the fallback. **Never a repo-local
  `.sendfox_token`;** both it and `.fal_token` were that mistake, and
  `scripts/check-secrets.py` fails if either returns.
- **The campaign is created and scheduled on Friday, with the letter, and
  `scripts/digest-campaign.py` is what does it.** `--schedule --file <draft> --slug <slug>`
  renders the email body through `digest-email.py`, posts the campaign, and sets
  `scheduled_at` to 06:00 CT read off the letter's own offset (12:00 UTC in CST, 11:00 in
  CDT), so SendFox's scheduler sends it whether or not anyone is at the machine. It is
  idempotent: a campaign that already exists for that subject is reported, not duplicated.
  **The rule, since 28NOV26: publishing is the approval.** Philip — "If something is good
  enough to publish, it's good enough to send." The campaign is created from whatever is
  published, by two jobs that ask before they act: `weekly-integrity`'s Friday 21:00 fire
  runs `--schedule --next`, which creates the campaign for the soonest dated letter and sets
  its 06:00 CT send, and `digest-release` repeats it at 05:53 on the letter it releases, so a
  Friday that ends without a campaign no longer costs the week. Both are idempotent — a
  campaign already scheduled or sent is reported, not duplicated — and both fail only when
  SendFox refuses. `--schedule --file <draft> --slug <slug>` remains the hand command, and a
  `scheduled_at` that has already passed is moved two minutes ahead rather than named in the
  past, because launchd runs a missed job on wake.
  **The letter is due on Friday, not Saturday.** `com.huffmanwrites.digest-draft-watch` fires
  Friday 18:00 CT and alerts when the coming Saturday has no published letter, naming a
  `pending/` draft if one is waiting there. The writing window is Friday afternoon, so the
  check belongs at the end of it rather than inside it (Philip, 09DEC26: "Noon is too early.
  The newsletter is a Friday afternoon task."), and it leaves three hours before the 21:00
  sweep has something to schedule. A letter published after
  21:00 still sends at 06:00, because `digest-release` schedules it at 05:53, but the body is
  then frozen at 05:53 rather than at 21:00, which is less room to fix a mistake in it.
  **This exists because the send had no owner.** On 2026-11-07 the page released on time at
  05:53 CT, the letter had been reviewed the evening before, and no email arrived: the
  campaign had never been created. The rule became "a letter is not finished until `--check`
  exits 0 for its date" — and on 28NOV26 that rule was met by a sentence rather than by a job,
  the letter was published on the 27th and held for review, and no inbox received a letter the
  site had been serving since 05:53. That is why the hold was retired rather than moved:
  **review the letter before it is published**, because a published letter now sends itself.
- **Send:** the `pending/` file is the newsletter body and the page source at once; it goes
  out through the SendFox API, whose `form-action` the site CSP whitelists.
- **The email body is rendered by `scripts/digest-email.py`, not by hand.** It converts the
  draft with Pandoc and prepends the masthead: the PRH logo, the words **Stoic Saturday**
  letterspaced, and the send date read off the draft's own `date` field. Then the body, then
  the site/unsubscribe footer.
  `python3 scripts/digest-email.py pending/<draft>.md --slug <slug> --out /tmp/letter.html`.
  **`--slug` is not optional:** render without it and the footer's read-on-the-site link
  points at `/posts/digests/<draft filename>/`, a 404 inside every email.
  **The logo is the books' logo**, `static/img/prh-logo.png` — the horse-in-ring with the
  Chancery PRH wordmark, the same artwork every title page in `~/Developer/LaTeX/AllMyBooks`
  carries via `~/texmf/tex/latex/miscImages/prh-logo.png`, copied here at 288 px so the
  masthead displays it at 120 px. Do not redraw it. It is served from `www.` because an email
  client will not follow the apex 301, so the image has to be deployed before a campaign is
  created from it.
  Nothing else is styled: the letter is edited in the draft, not in a template. The masthead
  was added 2026-10-24 at Philip's request, as an increment of one — a later typographic pass
  is a separate change, not something to fold into this one.
- **Before you send, confirm the page resolves.** Fetch
  `https://www.huffmanwrites.org/posts/digests/<slug>/` and require a 200 whose `<title>` carries
  the digest's title. The page is live by ~05:56 CT (see *Cadence* above); sending first means
  the email's link 404s for the first readers. If the page is not up, the send is early, not
  the page. **This check only applies to a letter sent by hand.** A campaign *scheduled*
  through the API the day before has no human at send time, so the check belongs at scheduling
  time — where the page is not live yet — and cannot substitute for the margin. Schedule the
  campaign for **06:00 CT**, and if the deploy is slow that morning, cancel or move the
  campaign rather than let it link a page that has not landed.
- **After the send:** move the draft to `pending/archive/` (never delete). It is untracked, so
  this is a local move and owes no commit; then create the Hugo page at
  `content/posts/digests/<slug>.md` with the frontmatter above — or, when the page is prepared
  ahead of the send (the PR flow), it already exists and only the local archive move remains.

## What is not gated

- **The reflection is a writing judgment.** Its floor is three paragraphs, but no gate counts
  them or reads them, and none can check that the reflection is the letter's center rather
  than a restatement of the items. Whether it is worth reading is the part a reader is owed,
  and it is yours.
- **The roundup judgment is a writing decision.** No gate checks which installment is the
  most recent, which one you surface, or whether your sentence states what it found. That is
  the part a reader is owed, and it is yours.
- **The mechanical half is enforced**, in CI or in the weekly integrity sweep: dead links
  (`scripts/check-links.py`), placeholder anchors and report frontmatter
  (`scripts/check-report-frontmatter.py --anchors-corpus`), content frontmatter
  (`scripts/check-content-frontmatter.py`), quotation citations
  (`scripts/check-quotes.py`), dashes (`scripts/check-emdashes.py`), and prepositions
  (`scripts/check-prepositions.py`). All of those fail the deploy.
- A human edits the digest before it sends, so the gates are a floor rather than the whole
  review. Write to the publishing standard anyway: an edit catches a bad sentence, not a
  fabricated one.
