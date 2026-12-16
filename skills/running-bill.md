# Skill: The Running Bill

A weekly column of contempt for Donald Trump, published on **Fridays**. Philip,
11DEC26: *"I want to establish a weekly post that is an expression of contempt
for Trump. Every Friday morning we'll discuss the topic."*

Three decisions were made the same afternoon and they govern everything below.

- **The name is The Running Bill.** Every installment opens with the standing
  bill and then argues one charge.
- **Philip reads it before it posts.** No launchd job **publishes** this column;
  `com.huffmanwrites.running-bill-draft` drafts it on Thursday morning and
  `com.huffmanwrites.running-bill-watch` alerts on a Friday without one (both
  below). Contempt stated as a factual charge is the highest-risk copy on this
  site, and the owner's eyes are part of the process, not an obstacle to it.
  Philip, 14DEC26: "Schedule the Running Bill for Thursday morning" — the
  writing moved a day earlier; the reading did not move.
- **It complements the Monday Weekly Satire rather than replacing it.** That
  column is comedy; this one never tells a joke. If a sentence would work in
  both, it belongs in neither.

---

## The rule that outranks everything

**Every claim resolves to a page that was fetched.** The column's whole force is
that it is checkable, and a hostile reader is the intended reader. One invented
quotation, figure, name or date and the series is worth nothing, because every
future installment inherits the doubt.

This is not new policy; it is `skills/weekly-satire.md`'s first rule and
CLAUDE.md's prime directive, restated because a column built on contempt will be
tempted every single week to let the adjective do the work of the document.

- **Never construct a URL.** Fetch it or do not cite it.
- **Quotations are verbatim**, including the speaker's errors, and a quotation
  whose wording cannot be linked does not appear in quotation marks.
- **A name, initial, suffix or figure inside quotation marks is read off the
  page**, never reconstructed.
- **Figures come from the collector, not from memory.** Run
  `python3 scripts/running-bill-figures.py` and copy what it prints. If it
  cannot reach Treasury, the installment states the gap rather than reusing last
  week's number as though it were this week's.

## The form

Four parts, in this order, every week.

1. **The bill.** Two lines, dated, from the collector: the public debt added
   since 20JAN25, and the dollars the government refunded after the Supreme
   Court struck down the IEEPA tariffs. The number only ever moves one way, and
   stating it first is the column's argument in miniature: this is not a
   grievance, it is an account.
2. **One charge.** Not a list. One act, named in the first sentence, and then
   the documents that establish it. A reader who disagrees must be able to see
   exactly what they are disagreeing with.
3. **The chain.** Why the act matters: who paid, who was left exposed, what it
   bought. This is where contempt is earned rather than asserted, and it is the
   only place where cause may be claimed. Say "because" only when a fetched page
   says it, and otherwise say "after."
4. **The cost.** One short paragraph, no rhetoric, stating what the week's act
   cost in the currency the column has been counting: dollars, days, or lives.
   If the honest answer is "nothing measurable yet," write that. A column that
   inflates a cost once has to inflate it every week to stay interesting.

Roughly 900–1,400 words. It is a column, not an essay; the letter of 11DEC26 said
everything at once, and this says one thing a week. An installment built on two
verdicts, as the first one is, runs at the top of that range; a single charge
runs at the bottom.

**Derision is a form of argument here, not a substitute for one.** Philip asked
for the first installment to say plainly that the subject is a coward and a fool,
semi-civilly. The way that survives fifty-two weeks is to define both words
narrowly, in conduct terms a reader can test, and then let the documents do the
accusing. An epithet that arrives before its evidence is a mood; the same epithet
after it is a finding.

## The seven-day rule

**At least one fact in every installment must come from the seven days before
its date.** The standing bill is the spine, not the subject. A column that
recycles the greatest hits is a scrapbook, and the reader can tell by the third
week.

Carry the publication date from the `## Sources` line, in the house APA shape
(`(2026, December 8)`), so the recency is checkable rather than claimed.
`scripts/check-satire-recency.py` implements exactly this test for the Monday
column and can be pointed at a Running Bill draft; it is not wired into the
shared gate list, for the same reason it is not wired for satire (see
CLAUDE.md, "Things to know before editing the Weekly Satire job").

## What contempt is not

- **Not an insult standing where a fact should be.** "Stupid" is permitted only
  when the sentence immediately supplies the act and the consequence that make
  it a description rather than a mood.
- **Not mind-reading.** Do not tell the reader what he wanted, feared, or knew.
  Report what he did and what the record says he said. The record is more
  damning than any motive you could assign, and motive is the one thing a reader
  cannot check.
- **Not a prediction.** "This will cost him" is not a charge. Wait for the
  result and bill it.
- **Not the same charge twice.** Each week's act must be a different act, or a
  new development in an old one. Repetition is what makes contempt boring, and
  boring contempt is a gift to its subject.

## Publishing, by hand

1. Pick the charge with Philip on Friday. If he has not named one, propose three
   and say what document proves each; do not draft speculatively.
2. Run `python3 scripts/running-bill-figures.py` and paste its two lines.
3. Write to `content/posts/essays/running-bill-YYYY-MM-DD.md`, with the fixed
   plate, `featuredOnHome: true`, and the closing attribution line.
4. Run the gates:
   `check-emdashes.py --file`, `check-prepositions.py --file`,
   `check-quotes.py --file`,
   `check-column-quotes.py --file` (the column's prose quotations),
   `check-links.py --online --titles --file`,
   `check-quote-names.py --online --file`,
   `check-report-frontmatter.py --file`, `check-hero-paths.py`.
5. Build twice: `hugo --gc --minify`, then
   `hugo --buildDrafts --buildFuture --destination <tmp>` with the draft render,
   which is how a `draft: true` slip is caught.
   **A future `date:` drops the page from both builds**, `--buildDrafts`
   included, because `buildFuture` is false: on 11DEC26 a draft stamped 15:00
   rendered nothing at 14:15 and the failure looked like a missing file. Two
   ways out, and the Thursday job takes the first: pass `--buildFuture` with
   `--buildDrafts` so the future-dated draft renders (measured 14DEC26 —
   `running-bill-2026-12-18.md` renders with the flag and not without it), or
   stamp the draft in the past and set the real date at publish. A build that
   reports OK while rendering nothing is the failure this step exists for.
6. Push, verify the page serves its own title
   (`scripts/verify-published.py --article <path>`), then mirror with
   `scripts/mirror-post.sh <path>`.

A gate failure means the artifact is fixed, not the gate. A citation that went
stale is corrected to an archived copy; a claim that cannot be sourced is
dropped, and the dropping is stated in `SESSION_STATE.md`.

## The Thursday draft

`com.huffmanwrites.running-bill-draft` fires **Thursday 08:00 CT** and writes
`content/posts/essays/running-bill-<Friday>.md` with `draft: true`, uncommitted,
for the review a day later. It is the writing that moved; publishing stays by hand.

- **The ledger is collected, not recalled.** The runner runs
  `python3 scripts/running-bill-figures.py` first and hands the writer its exact
  output; a collector failure aborts before the writer runs, because a column
  without its ledger is a mood with citations.
- **The charge is the writer's choice, on the record.** The job has no
  conversation with Philip, so the brief asks for the single act with the
  strongest documentary record from the seven days before the column runs, and
  says so in one sentence. He overrules the choice if he wants another — cheaper
  than a week with no draft. That is the one place this brief departs from
  "pick the charge with Philip", and it is stated in the prompt.
- **It refuses to overwrite.** An existing draft for that Friday is a hand edit
  and outranks a scheduled one; the runner logs it and exits 0. The 18DEC26
  installment was written three days before the first Thursday run could fire.
- **Gates before the review:** the shape (`--validate`: series plate, the date in
  the title, the attribution line, `## Sources` with a date inside the seven-day
  window, 700–1600 words, no placeholders), `check-emdashes`, `check-prepositions`,
  `check-column-quotes` (online), `check-hero-paths`, and both builds including
  `--buildDrafts`, which is the one that renders a `draft: true` file. A failure
  leaves the draft in place for repair and alerts; it never deletes work. The
  quotation gate fails the run only on exit 1: exit 3 means no page carrying a
  quotation could be read, which is a fact about the checker.
- **Smoke without spending a draft:** `RUNNING_BILL_DRAFT_SMOKE=1` replaces the
  brief with a one-line reply, and `RUNNING_BILL_DRAFT_TODAY=YYYY-MM-DD` pins the
  clock (`RUNNING_BILL_DRAFT_LOG_DIR`, `…_ALERT` keep a rehearsal out of the real
  log and the banner).
- **Run it by hand:**
  `RUNNING_BILL_DRAFT_TODAY=2026-12-17 scripts/running-bill-draft-runner.sh`.
  Log: `~/Library/Logs/running-bill-draft.out.log`.

## The watchdog

`com.huffmanwrites.running-bill-watch` fires **Friday 07:30 CT** and alerts when
that Friday has no installment, because a column that requires a conversation is
exactly the kind that goes quiet without anything noticing. It exits 0 when the
piece exists, 0 before 06:00, and alerts once per date.

**It checks the most recent Friday, not today.** The plist fires Fridays, but
launchd runs a missed `StartCalendarInterval` on wake, so a run can land on the
Saturday; asking for today's file then reported a day the series never publishes
as missing, and the banner sent its reader to publish on the wrong day. Measured
14DEC26 on the job's first by-hand run — a Monday asked for
`running-bill-2026-12-14.md` and called the published 11DEC installment missing.
A late run now answers the question the job asks.

The clock is injectable (`--now`) and the content root is injectable
(`--section`) for the same reason `sitrep-watchdog.py`'s are: a test that reads
the real corpus on the real date goes red the week the column publishes, inside
its own run. `TestNoTestAssertsAboutToday` enforces the shape.

### Re-verifying the draft before it publishes

**The column is written on Thursday and read on Friday, and that gap is where
citations rot.** The draft runner checks the draft's *shape*; nothing looked at
whether its sources still said what the draft claimed. Measured: the 11DEC26
column's citations were repaired after it published, and a SITREP's BBC anchor
had to be followed to a re-headlined page. So the 07:30 fire now also runs
`scripts/check-draft-freshness.py` on whichever version of the file it finds:

- **links** — `check-links.py --online --titles --file`, whose title comparison
  is the one check that can see a link resolving to the *wrong* article. That
  comparison is deliberately non-fatal in the gate itself; here its lines are
  counted as findings.
- **markers** — every inline `([Publisher, 12 December 2026](#sources))` must
  name a source the `## Sources` list carries, on the date claimed. The marker
  is the only thing tying a sentence to the page it came from.
- **figures** — every date-bound dollar figure is re-derived: the debt from
  Treasury's record for that day (and the check names the record when the day
  named is not a business day), the refund from `data/running-bill.yml`.

- **quotations** — every quoted span must appear on the page its marker cites.
  The rule lives in `check-column-quotes.py`, which the freshness run calls; the
  column is the one shape in this corpus whose citations are machine-readable,
  so a quotation resolves to exactly the pages its line claims: the marker
  nearest it on that line, then the `## Sources` entry that marker names, dated
  as the marker dates it. A span split by `...` is checked in segments of three
  words or more; a quotation with no marker on its line is a note, never a
  finding, because some correct prose cites in the sentence before.

**Two walls, named rather than accused:** Congress.gov's CRS products answer
`403`, and the Federal Register answers `200` with a "Request Access" interstitial
— measured 16DEC26, when the gate read that page as the order and called a
correctly cited quotation missing. A page that cannot be read is reported as
unverifiable and counted in the coverage line. It is a claim about the checker,
never about the source.

Exit: 0 fresh, 1 findings, 3 the sources were not read (a `--no-fetch` run is
never reported fresh), 4 no `## Sources` to verify against. A blocked host is a
note, never a finding: "we could not look" is not "it is wrong".

Run it by hand before publishing:

```
python3 scripts/check-draft-freshness.py --file content/posts/essays/running-bill-2026-12-18.md
```

It reads any post with a `## Sources` block, so it is not confined to this
series; only the figure frames are the column's own.

## Fixed plate

`178-running-bill_16x9.webp` and `178-running-bill_4x5.webp`, pinned per
installment. Do not give an individual week its own hero. The plate is a stack
of thick marble discs, each offset from the one beneath, gold veins showing at
the edges, deep navy ground: a tally that only accumulates. Seed 1784 (wide) and
1782 (tall), prompt `/tmp/p178c.txt` and `/tmp/p178b.txt` as run on 11DEC26.

**Generate no lettering on a plate.** The first attempt asked for chiselled
tally marks and FLUX rendered rows of garbled numerals across the stone, which at
column width reads as a defect rather than a texture. The negative has to name
it: "no numerals, no inscriptions, no symbols, no text of any kind".

## Why the numbers are stated first

Because they are the only part of the argument the subject cannot answer. He can
dispute a characterization, deny a motive, attack the writer; he cannot deny the
Treasury's own figure or the Court's own opinion. The column opens with what is
not in dispute so that everything after it is measured against something solid.
