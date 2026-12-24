#!/usr/bin/env python3
"""Draft the Stoic Saturday reflection on Thursday afternoon.

WHY THIS EXISTS. Philip, 14DEC26: "Schedule the reflection for Thursday
afternoon." The letter is written on Friday afternoon (his rule of 05NOV26) and
the reflection is its centre; giving it a day of its own means Friday assembles
a letter around a piece that already exists rather than finding one.

What lands is a draft, not a letter: `pending/<Saturday>-reflection.md`, which is
gitignored — a working file owes no commit. Since 23DEC26 the letter's hero plate
is made in the same run (`static/img/articles/<NN>-<slug>_{16x9,4x5}.webp`, graded
onto the house navy, and `pending/<Saturday>-plate.txt` naming the four hero
fields), so Philip's Friday morning is writing only. Philip reads and rewrites the
reflection on Friday, then the ordinary flow builds the letter around it,
publishes the page and sends at 06:00. Nothing here publishes, commits or sends.

Where the subject comes from. The model cannot know what Philip is thinking
about, so the brief points it at the week this site actually published — the
seven SITREPs, the week's essays, the Running Bill — and asks for one idea found
there. That is a defensible subject for a review to accept, reject or replace,
and it is the only kind of subject a scheduled writer can honestly offer.

Exit codes: 0 due or valid; 3 not due; 4 the draft does not hold the shape.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PENDING = REPO / "pending"
THURSDAY = 3
FRIDAY = 4
SATURDAY = 5
MIN_WORDS = 250
# The word count is a goal, not an absolute limit (Philip, 23DEC26): a longer
# reflection is reported for review and never failed. The floor below is the
# only word rule a gate enforces.
WORD_GOAL = 600
MIN_PARAGRAPHS = 3
PLACEHOLDERS = ("TODO", "TBD", "[insert", "XXX")
QUOTE_LINE = re.compile(r"^\s*>\s*[\"“]", re.M)
ATTRIBUTION_LINE = re.compile(r"^\s*>\s*[—–]", re.M)


class Invalid(Exception):
    """The draft does not hold the shape. Exit 4."""


def next_saturday(today: dt.date) -> "dt.date | None":
    """The Saturday this run is about: two days out on Thursday, tomorrow on
    Friday.

    Friday is included because launchd runs a missed StartCalendarInterval on
    wake. A reflection drafted at 08:00 Friday is still a day ahead of the send,
    and refusing it would leave the letter with nothing but the assembler's own
    invention.
    """
    if today.weekday() == THURSDAY:
        return today + dt.timedelta(days=2)
    if today.weekday() == FRIDAY:
        return today + dt.timedelta(days=1)
    return None


def target_path(saturday: dt.date, pending: Path | None = None) -> Path:
    """The draft's path. `pending` is injectable so a test never reads or
    writes the real pending/ directory."""
    return (pending or PENDING) / f"{saturday.isoformat()}-reflection.md"


def _assembly_module():
    """The sibling that owns the plate's number, its file names and its check.

    Loaded by path, the pattern `digest-draft-watch.py` uses for the campaign
    module, so "the next plate" and "what a plate must hold" each have one
    definition rather than two that drift.
    """
    import importlib.util
    path = Path(__file__).resolve().parent / "digest-assembly.py"
    spec = importlib.util.spec_from_file_location("digest_assembly", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def body_of(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[end + 4:]
    return text


def paragraphs(body: str) -> "list[str]":
    """Prose paragraphs only: no headings, no blockquote, no horizontal rule."""
    out = []
    for block in re.split(r"\n\s*\n", body):
        block = block.strip()
        if not block or block.startswith(("#", ">", "---")):
            continue
        out.append(block)
    return out


def validate(path: Path, saturday: dt.date) -> "tuple[list[str], list[str]]":
    problems: list[str] = []
    notes: list[str] = []
    if not path.is_file():
        raise Invalid(f"no draft at {path}")
    text = path.read_text(encoding="utf-8")
    body = body_of(text)

    words = len(body.split())
    if words < MIN_WORDS:
        problems.append(f"{words} words; the reflection is at least {MIN_WORDS}")
    elif words > WORD_GOAL:
        # A goal, not a ceiling (Philip, 23DEC26): reported for the reviewer,
        # never a failure. The floor above is the only word rule that is.
        notes.append(f"{words} words, past the {WORD_GOAL}-word goal "
                     f"(a target, not a ceiling)")
    if len(paragraphs(body)) < MIN_PARAGRAPHS:
        problems.append(f"{len(paragraphs(body))} prose paragraph(s); the letter's "
                        f"rule is at least {MIN_PARAGRAPHS}")
    if not QUOTE_LINE.search(body):
        problems.append('no epigraph: the draft needs a blockquote, `> "..."`')
    attribution = ATTRIBUTION_LINE.search(body)
    if not attribution:
        problems.append("no epigraph attribution line (`> — Author, *Work* ...`)")
    else:
        line = body[attribution.start():].split("\n", 1)[0]
        if "http" not in line:
            problems.append("the epigraph attribution carries no source link")
        if not re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", line):
            problems.append("the epigraph attribution names no year")
    for mark in PLACEHOLDERS:
        if mark in text:
            problems.append(f"placeholder left in the text: {mark}")
    return problems, notes


def plate_brief(saturday: dt.date, pending: Path | None = None) -> str:
    """The plate half of a brief: one paragraph, four commands, four spec lines.

    One definition, used by the full brief and by the plate-only one, because two
    copies of a command line drift and the drift shows up as an image nobody can
    find.
    """
    assembly = _assembly_module()
    plate = assembly.next_plate()
    folder = pending or PENDING
    prompt_file = folder / f"{saturday.isoformat()}-plate-prompt.txt"
    spec_file = assembly.plate_spec_path(saturday, pending)
    prompt_show = assembly.shown(prompt_file)
    spec_show = assembly.shown(spec_file)
    return (f"""THE PLATE. The letter's hero image is made today, so Friday is writing
only. This letter's number is {plate}; the slug is yours to choose from the
reflection's own phrase. Read {REPO / 'skills/hero-image-workflow.md'} first.
Write the image prompt to {prompt_show} — Parian marble, deep midnight navy, one
raking shaft of warm gold light, conceptual rather than literal, no text — then
run these four commands exactly, with the same slug in all four:

    python3 scripts/hero-image.py --prompt-file {prompt_show} --aspect 16:9 --seed {plate} --out /tmp/{plate}-<slug>_16x9.webp
    python3 scripts/hero-image.py --prompt-file {prompt_show} --aspect 4:5 --seed {plate} --out /tmp/{plate}-<slug>_4x5.webp
    python3 scripts/grade-hero-navy.py /tmp/{plate}-<slug>_16x9.webp static/img/articles/{plate}-<slug>_16x9.webp
    python3 scripts/grade-hero-navy.py /tmp/{plate}-<slug>_4x5.webp static/img/articles/{plate}-<slug>_4x5.webp

Then write {spec_show}, exactly these four lines and nothing else:

    hero_desktop=img/articles/{plate}-<slug>_16x9.webp
    hero_mobile=img/articles/{plate}-<slug>_4x5.webp
    hero_alt=<one sentence saying what is in the image, for a reader who cannot see it>
    hero_caption=<the line the plate earns: a second layer of meaning, never the alt text>

A gate after you finish checks that the spec names both files, that each is a real
WebP of a sane size, and that the caption is not the alt text repeated. If a
generation fails, say so and stop — do not write a spec naming a file that does
not exist, because Friday would carry an empty hero onto a page that still
returns 200.""")


def plate_prompt(saturday: dt.date, pending: Path | None = None) -> str:
    """The brief for the plate alone, when the reflection already exists.

    The full run exits before the plate step once a reflection is in place, and
    that left a plate unmade for the 2027-01-02 letter: the reflection was written
    early, so Thursday had nothing to do and Friday would have carried image work
    into the morning Philip asked to keep for writing. Nothing in this brief
    touches the reflection.
    """
    reflection = target_path(saturday, pending)
    shown_reflection = _assembly_module().shown(reflection)
    return f"""Read {shown_reflection}: it is the reflection this letter is built around,
already written and reviewed. Do not edit it, and do not rewrite any part of it.

Read {REPO / 'skills/hero-image-workflow.md'}, then make this letter's hero plate
from the reflection's own idea rather than from its topic — one image, the way a
plate works, not a collage of the argument.

{plate_brief(saturday, pending)}

Do not write the letter, the week's items, the reports roundup or The Practice.
Do not touch the reflection."""


def prompt(saturday: dt.date, pending: Path | None = None) -> str:
    """The writer's brief. It names the week's material and the shape, no more."""
    week = [(saturday - dt.timedelta(days=n)).isoformat() for n in range(1, 8)]
    sitreps = [f"{REPO}/content/posts/sitrep/sitrep-{d}.md" for d in week]
    available = [p for p in sitreps if Path(p).is_file()]
    path = target_path(saturday, pending)
    plate_text = plate_brief(saturday, pending)
    return f"""Read {REPO / 'skills/weekly-digest.md'}, especially the section on the
reflection: it is the centre of the letter, at least three well-written
paragraphs, and the epigraph is chosen to suit it.

Then read this week's material, which is what the reflection must be about — one
idea found in the week, not a survey of it:

{chr(10).join(available) if available else '(no SITREP files found for the week)'}

Also read the last two letters in {REPO}/content/posts/digests/ so the reflection
does not repeat a subject the readers have already had.

Write to {path} — that exact path, nothing else:

    # Reflection — {saturday.isoformat()}

    > "<one epigraph, verbatim>"
    > — Author, *Work*, §N (trans. Translator, Year), [link to the page carrying the wording](https://...)

    <paragraph 1>

    <paragraph 2>

    <paragraph 3>

    ...

Rules, each of which a gate checks after you finish:
- at least {MIN_WORDS} words of prose, at least {MIN_PARAGRAPHS} paragraphs;
- the epigraph is a real quotation in a named translation, fetched now, and the
  link must open the page that carries those exact words; if the wording cannot
  be linked, drop the quotation marks and attribute the idea in prose instead —
  an epigraph with no link is not acceptable in this file;
- verbatim means verbatim, including archaic spelling and the translator's
  punctuation; the link carries the rendering, not merely the work;
- no more than 3 em dashes; no sentence-final preposition; no emoji;
- the reflection argues one thing and does work: something the reader can carry
  into the week, not a summary of the news;
- leave the file uncommitted (it is gitignored); a person rewrites it on Friday.

On length: {MIN_WORDS} words is the floor, and a gate checks it. About {WORD_GOAL}
words is the goal and not a ceiling — a longer reflection is reported for review
and never failed, so write to the thought and not to the number.

{plate_text}

Do not write the rest of the letter. Do not choose the week's news items, the
reports roundup or The Practice — Friday's assembly does that around this.
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="report whether the reflection is due (and absent)")
    ap.add_argument("--prompt", action="store_true", help="print the writer's brief")
    ap.add_argument("--plate-prompt", action="store_true",
                    help="print the brief for the plate alone, when the reflection "
                         "already exists")
    ap.add_argument("--validate", metavar="FILE", help="validate a finished draft")
    ap.add_argument("--date", metavar="YYYY-MM-DD",
                    help="the Saturday the reflection is for")
    ap.add_argument("--today", metavar="YYYY-MM-DD",
                    help="treat this as the current date (tests, and a missed fire)")
    ap.add_argument("--pending", metavar="DIR",
                    help="the pending directory (default: the repo's), so a test "
                         "never reads the live drafts")
    args = ap.parse_args(argv)

    try:
        today = (dt.date.fromisoformat(args.today) if args.today
                 else dt.date.today())
    except ValueError:
        print(f"digest-reflection: --today wants YYYY-MM-DD, got {args.today!r}",
              file=sys.stderr)
        return 2

    pending = Path(args.pending) if args.pending else None

    if args.check:
        saturday = next_saturday(today)
        if saturday is None:
            print(f"not due: {today.isoformat()} is a {today.strftime('%A')}, and "
                  f"the reflection is written on the Thursday before the letter")
            return 3
        path = target_path(saturday, pending)
        if path.exists():
            print(f"drafted: {saturday.isoformat()} {path}")
            return 5
        print(f"due: {saturday.isoformat()} {path}")
        return 0

    if args.date:
        try:
            saturday = dt.date.fromisoformat(args.date)
        except ValueError:
            print("digest-reflection: --date wants YYYY-MM-DD", file=sys.stderr)
            return 2
    else:
        saturday = next_saturday(today)
        if saturday is None:
            print("digest-reflection: --date is required outside Thursday/Friday",
                  file=sys.stderr)
            return 2

    if args.plate_prompt:
        print(plate_prompt(saturday, pending))
        return 0

    if args.prompt:
        print(prompt(saturday, pending))
        return 0

    if args.validate:
        try:
            problems, notes = validate(Path(args.validate), saturday)
        except Invalid as exc:
            print(f"digest-reflection: {exc}", file=sys.stderr)
            return 4
        for note in notes:
            print(f"digest-reflection: {note}")
        if problems:
            for problem in problems:
                print(f"digest-reflection: {problem}", file=sys.stderr)
            return 4
        print(f"digest-reflection: {args.validate} holds the shape")
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
