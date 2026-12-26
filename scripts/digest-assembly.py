#!/usr/bin/env python3
"""Assemble Friday's Stoic Saturday letter around Thursday's draft reflection.

WHY THIS EXISTS. Philip, 15DEC26: schedule Friday's assembly for 15:30. Thursday
drafts the reflection (`digest-reflection`, 14:00), and until now Friday's
assembly was a hand task with no clock on it. This job puts the assembly at
15:30, which leaves the letter in `pending/` for review three hours before the
21:00 sweep schedules its campaign and fifteen before the 18:00 draft watch that
asks whether a letter exists at all.

What lands is a draft, not a publication: `pending/<Saturday>.md`, which is
gitignored, so a working file owes no commit. Nothing here publishes, commits or
sends. Philip reads and edits it on Friday; `digest-release` still owns the page
at 05:53 and the campaign at 06:00.

Where the parts come from. The reflection is copied from
`pending/<Saturday>-reflection.md` and is not rewritten: it is the letter's
centre, reviewed on its own terms on Thursday. The week's items come from the
posts this site published in the seven days before the letter. The roundup comes
from the newest installment of each publishing series, computed here rather than
recalled.

Exit codes: 0 due or valid; 3 not due; 4 no reflection to assemble around;
5 a letter already exists; 2 bad arguments.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONTENT = REPO / "content" / "posts"
PENDING = REPO / "pending"
ARTICLES = REPO / "static" / "img" / "articles"
SKILL = "skills/weekly-digest.md"
ATTRIBUTION = "*PRH | [huffmanwrites.org](https://www.huffmanwrites.org) | © Philip Huffman*"
LIFT = (5, 53)
SERIES = {
    "Senate Race Report": ("essays", "senate-race-report-", "/posts/essays/senate-race-report-"),
    "Docket Report": ("essays", "docket-report-", "/posts/essays/docket-report-"),
    "Bond Market's Next Ninety Days": ("investing", "bond-market-ninety-days-", "/posts/investing/bond-market-ninety-days-"),
    "S&P 500's Next Ninety Days": ("investing", "sp500-next-ninety-days-", "/posts/investing/sp500-next-ninety-days-"),
    "Chiefs Report": ("sports", "chiefs-report-", "/posts/sports/chiefs-report-"),
    "Global SITREP": ("sitrep", "sitrep-", "/posts/sitrep/sitrep-"),
}
REQUIRED_SECTIONS = ("**The reflection**", "**The weekly reports**", "**The Practice**", "## Sources")
DATE_FILE = re.compile(r"(\d{4}-\d{2}-\d{2})\.md$")
PLACEHOLDERS = ("TODO", "TBD", "[insert", "XXX")
MIN_WORDS = 900


class Invalid(Exception):
    """The letter does not hold the house shape. Exit 4."""


def next_saturday(today: dt.date) -> "dt.date | None":
    """The Saturday this run is about: tomorrow on Friday, today on Saturday.

    Saturday is included so a fire missed on Friday (launchd runs a missed
    StartCalendarInterval on wake) still assembles rather than silently
    skipping the week.
    """
    if today.weekday() == 4:
        return today + dt.timedelta(days=1)
    if today.weekday() == 5:
        return today
    return None


def target_path(saturday: dt.date, pending: Path | None = None) -> Path:
    return (pending or PENDING) / f"{saturday.isoformat()}.md"


def reflection_path(saturday: dt.date, pending: Path | None = None) -> Path:
    return (pending or PENDING) / f"{saturday.isoformat()}-reflection.md"


def frontmatter(text: str) -> "dict[str, str]":
    if not text.startswith("---\n"):
        raise Invalid("the file does not open with frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise Invalid("the frontmatter is not closed")
    data: dict[str, str] = {}
    key = None
    for line in text[4:end].splitlines():
        if line.startswith("  - ") and key:
            data[key] = (data.get(key, "") + " " + line[4:]).strip()
            continue
        m = re.match(r"([A-Za-z_]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            data[key] = m.group(2).strip().strip('"')
    return data


def body_of(text: str) -> str:
    end = text.find("\n---", 4)
    return text[end + 4:] if end != -1 else text


def newest_installment(section: str, prefix: str) -> "tuple[str, str] | None":
    folder = CONTENT / section
    if not folder.is_dir():
        return None
    best = None
    for path in folder.glob(f"{prefix}*.md"):
        m = DATE_FILE.search(path.name)
        if m:
            best = max(best, (m.group(1), path.name[:-3])) if best else (m.group(1), path.name[:-3])
    return best


def week_items(saturday: dt.date) -> "list[str]":
    """The posts published in the seven days before the letter, newest last.

    Read from frontmatter `date:`, not from the filesystem, because a file's
    mtime says when it was edited rather than when it was published.
    """
    start = saturday - dt.timedelta(days=7)
    rows = []
    for path in sorted(CONTENT.rglob("*.md")):
        if "digests" in path.parts or "summaries" in path.parts or path.name == "_index.md":
            continue
        try:
            fm = frontmatter(path.read_text(encoding="utf-8"))
        except (Invalid, OSError):
            continue
        raw = fm.get("date", "")
        try:
            when = dt.datetime.fromisoformat(raw).date()
        except ValueError:
            continue
        if start <= when < saturday:
            rows.append((when.isoformat(), path.relative_to(REPO).as_posix()))
    rows.sort()
    return [f"{when}  {where}" for when, where in rows]


def next_plate() -> int:
    numbers = [int(m.group(1)) for p in ARTICLES.glob("*.webp")
               if (m := re.match(r"(\d+)-", p.name))]
    return (max(numbers) + 1) if numbers else 1


PLATE_SPEC_FIELDS = ("hero_desktop", "hero_mobile", "hero_alt", "hero_caption")


def plate_spec_path(saturday: dt.date, pending: Path | None = None) -> Path:
    return (pending or PENDING) / f"{saturday.isoformat()}-plate.txt"


def plate_spec(path: Path) -> "dict[str, str]":
    """`key=value` lines, the one machine-readable half of a hand-written plate."""
    data = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            data[key.strip()] = value.strip().strip('"')
    return data


def title_path(saturday: dt.date, pending: Path | None = None) -> Path:
    return (pending or PENDING) / f"{saturday.isoformat()}-title.txt"


def given_title(saturday: dt.date, pending: Path | None = None) -> str:
    """The title Philip chose, from one line of `pending/<Saturday>-title.txt`.

    A file rather than an argument because the plist runs the runner with no
    arguments: a title that only a hand-run could pass would never reach the
    scheduled assembly, and the writer would invent one instead. One line, with
    blanks and `#` comments ignored, so the file can say why as well as what.
    """
    path = title_path(saturday, pending)
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line
    return ""


def verify_plate(saturday: dt.date, pending: Path | None = None,
                 static: Path | None = None) -> "list[str]":
    """The plate Thursday makes: four hero fields and two real WebP files.

    Checked here rather than in a template because a hero path that names no
    file renders an empty box on a page that still returns 200 — the failure
    `check-hero-paths.py` exists for, one day earlier and in the file that will
    carry the fields.
    """
    problems: list[str] = []
    path = plate_spec_path(saturday, pending)
    if not path.is_file():
        return [f"no plate spec at {path}"]
    spec = plate_spec(path)
    for key in PLATE_SPEC_FIELDS:
        if not spec.get(key):
            problems.append(f"the plate spec is missing {key}")
    if (spec.get("hero_alt") and spec.get("hero_caption")
            and spec["hero_alt"].strip() == spec["hero_caption"].strip()):
        problems.append("hero_caption repeats hero_alt; the caption is a second layer")
    for key, suffix in (("hero_desktop", "_16x9.webp"), ("hero_mobile", "_4x5.webp")):
        value = spec.get(key, "")
        if not value:
            continue
        if not value.startswith("img/articles/"):
            problems.append(f"{key} is not under img/articles/: {value}")
            continue
        if not value.endswith(suffix):
            problems.append(f"{key} does not end {suffix}: {value}")
        target = (static or REPO / "static") / value
        if not target.is_file():
            problems.append(f"{key} names no file: {value}")
            continue
        head = target.open("rb").read(12)
        if head[:4] != b"RIFF" or head[8:12] != b"WEBP":
            problems.append(f"{key} is not a WebP file: {value}")
        if target.stat().st_size < 4096:
            problems.append(f"{key} is {target.stat().st_size} bytes; too small for a plate")
    return problems


def validate(path: Path, saturday: dt.date, pending: Path | None = None) -> "list[str]":
    """Every rule the letter must hold before a person is asked to read it."""
    text = path.read_text(encoding="utf-8")
    problems: list[str] = []
    try:
        fm = frontmatter(text)
    except Invalid as exc:
        return [str(exc)]

    required = ("title", "description", "date", "lastmod", "author",
                "sendfox_subject", "hero_desktop", "hero_mobile", "hero_alt",
                "hero_caption", "draft", "featuredOnHome", "tags")
    for key in required:
        if key not in fm or not fm[key]:
            problems.append(f"frontmatter is missing {key}")

    title = fm.get("title", "")
    if not title.startswith("Stoic Saturday: ") or len(title) <= len("Stoic Saturday: "):
        problems.append("title is not 'Stoic Saturday: <Phrase>'")
    if fm.get("sendfox_subject") != title:
        problems.append("sendfox_subject does not equal the title")
    chosen = given_title(saturday, pending)
    if chosen and title != chosen:
        problems.append(f"title is {title!r}, not the one Philip chose: {chosen!r}")
    if fm.get("draft", "").lower() != "false":
        problems.append("draft is not false")
    if fm.get("featuredOnHome", "").lower() != "true":
        problems.append("featuredOnHome is not true")
    tags = fm.get("tags", "")
    for tag in ("weekly-digest", "stoicism"):
        if tag not in tags:
            problems.append(f"tags do not name {tag}")

    stamp = fm.get("date", "")
    try:
        when = dt.datetime.fromisoformat(stamp)
    except ValueError:
        problems.append("date is not ISO 8601")
    else:
        if when.date() != saturday:
            problems.append(f"date is {when.date()}, not the letter's Saturday {saturday}")
        if (when.hour, when.minute) != LIFT:
            problems.append("date is not 05:53, the release hour")

    for field in ("hero_desktop", "hero_mobile"):
        value = fm.get(field, "")
        if value and not (REPO / "static" / value).is_file():
            problems.append(f"{field} names no file: {value}")

    body = body_of(text)
    for heading in REQUIRED_SECTIONS:
        if heading not in body:
            problems.append(f"the body has no {heading} section")
    if "See you next Saturday" not in body:
        problems.append("the body has no sign-off")
    if ATTRIBUTION not in body:
        problems.append("the body has no closing attribution")

    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines or not (lines[0].startswith('"') or lines[0].startswith("> ")):
        problems.append("the letter does not open with its epigraph")
    else:
        # The house epigraph is two lines: the quotation, then the attribution
        # carrying the source link. Read the whole opening block, not its first
        # line — `body.split("\n\n")[0]` was always empty because the body opens
        # with a blank line, so the fallback never ran and every correctly
        # sourced epigraph was accused of having no link.
        raw = body.splitlines()
        start = next(i for i, ln in enumerate(raw) if ln.strip())
        block = []
        for line in raw[start:]:
            if not line.strip():
                break
            block.append(line)
        if not any("](" in line for line in block):
            problems.append("the epigraph carries no link")

    for token in PLACEHOLDERS:
        if token in text:
            problems.append(f"placeholder text remains: {token}")

    words = len(body.split())
    if words < MIN_WORDS:
        problems.append(f"the letter is {words} words, under the {MIN_WORDS} floor")
    return problems


def shown(path: Path) -> str:
    """A path as the brief should print it: repo-relative when it can be."""
    try:
        return path.relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def prompt(saturday: dt.date, pending: Path | None = None, today: dt.date | None = None) -> str:
    letter = target_path(saturday, pending)
    reflection = reflection_path(saturday, pending)
    plate = next_plate()
    spec = plate_spec_path(saturday, pending)
    if spec.is_file():
        # Thursday's job made the plate from the reflection. Regenerating one
        # here would leave two paid images and a letter naming the one nobody
        # chose, so the assembly copies the four fields and nothing else.
        plate_block = (
            f"THE HERO PLATE. Thursday already made it: read {spec} and put its four\n"
            f"values into the frontmatter verbatim (hero_desktop, hero_mobile, hero_alt,\n"
            f"hero_caption). The two files exist and are graded onto the house navy.\n"
            f"Do not generate another image."
        )
    else:
        plate_block = (
            f"""THE HERO PLATE: this letter gets its own. The next free number is {plate}. Generate both sizes with
  python3 scripts/hero-image.py --prompt-file <file> --aspect 16:9 --seed <n> --out static/img/articles/{plate}-<slug>_16x9.webp
  python3 scripts/hero-image.py --prompt-file <file> --aspect 4:5 --seed <n> --out static/img/articles/{plate}-<slug>_4x5.webp
then grade both onto the house navy with
  python3 scripts/grade-hero-navy.py <source> <dest>
The prompt follows skills/hero-image-workflow.md: Parian marble, midnight navy, gold light, conceptual rather than literal, no text."""
        )
    chosen = given_title(saturday, pending)
    if chosen:
        title_line = (
            f"1. Frontmatter exactly as {SKILL} specifies: title {chosen!r}. Philip chose "
            f"that phrase and it is not yours to change, so copy it character for "
            f"character into `title` and `sendfox_subject`; then description, date "
            f"{saturday.isoformat()}T05:53:00-06:00, lastmod now, author, tags "
            f"weekly-digest and stoicism, hero_desktop/hero_mobile/hero_alt/hero_caption, "
            f"draft: false, featuredOnHome: true."
        )
    else:
        title_line = (
            f'1. Frontmatter exactly as {SKILL} specifies: title "Stoic Saturday: <Phrase>", '
            f"description, date {saturday.isoformat()}T05:53:00-06:00, lastmod now, author, "
            f"sendfox_subject equal to the title, tags weekly-digest and stoicism, "
            f"hero_desktop/hero_mobile/hero_alt/hero_caption, draft: false, "
            f"featuredOnHome: true."
        )
    items = week_items(today or saturday) or ["(this list is built at run time)"]
    series_lines = []
    for name, (section, prefix, url_prefix) in SERIES.items():
        found = newest_installment(section, prefix)
        if found:
            date, slug = found
            series_lines.append(f"- {name}: {date}, {url_prefix}{date}/")
        else:
            series_lines.append(f"- {name}: no installment published yet")
    return f"""Assemble this week's Stoic Saturday letter. Read {SKILL} first; it is the writer's brief and every rule below comes from it.

THE SATURDAY: {saturday.isoformat()}
THE REFLECTION (already drafted and reviewed; copy it verbatim, do not rewrite it): {shown(reflection)}
THE FILE TO WRITE: {shown(letter)}

WHAT THE LETTER IS, in order:
{title_line}
2. The epigraph: the reflection file's first two lines, copied verbatim, attribution and link included.
3. **The reflection** as a bold heading, then the reflection file's prose paragraphs, unchanged.
4. The week's items, each a bold lead-in followed by what happened. Source them from the posts published this week:
{chr(10).join('   ' + row for row in items)}
   Read each post you use; do not recall what it said. A claim you cannot find in a file this site published does not go in the letter.
5. **The weekly reports**: one or two sentences on the most recent installment of each series below, stating what it found, with the link. Fetch each URL before writing it; a series with nothing published says so.
{chr(10).join('   ' + row for row in series_lines)}
6. **The Practice**: one concrete exercise for the reader, drawn from the reflection's argument.
7. The sign-off "See you next Saturday. — Phil", the sources line, the ## Sources list, and the closing attribution {ATTRIBUTION}

{plate_block}

WRITING RULES, all enforced: never end a sentence with a preposition; no more than three em-dashes in prose you write; every direct quotation carries a resolvable link containing its wording, and a translated author names the translator and year; never construct a URL you have not fetched; link text names the thing cited, never "text" or "here".

BEFORE YOU FINISH: run python3 scripts/check-emdashes.py --file {shown(letter)} and python3 scripts/check-prepositions.py --file {shown(letter)} and fix what they report.

DO NOT publish, commit, push, create a campaign, or touch content/posts/digests/. The letter stays in pending/ for Philip's review.
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="is a letter due?")
    ap.add_argument("--prompt", action="store_true", help="print the writer's brief")
    ap.add_argument("--validate", metavar="FILE", help="check an assembled letter")
    ap.add_argument("--verify-plate", action="store_true",
                    help="check the Thursday plate spec and the two files it names")
    ap.add_argument("--date", help="the letter's Saturday (YYYY-MM-DD)")
    ap.add_argument("--today", help="pin the clock (YYYY-MM-DD)")
    ap.add_argument("--pending", help="alternate pending directory")
    args = ap.parse_args(argv)

    pending = Path(args.pending) if args.pending else None
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()

    if args.validate:
        if not args.date:
            print("digest-assembly: --date is required with --validate", file=sys.stderr)
            return 2
        saturday = dt.date.fromisoformat(args.date)
        try:
            problems = validate(Path(args.validate), saturday, pending)
        except (Invalid, OSError) as exc:
            print(f"digest-assembly: {exc}", file=sys.stderr)
            return 4
        if problems:
            for problem in problems:
                print(f"digest-assembly: {problem}", file=sys.stderr)
            return 4
        print(f"digest-assembly: {args.validate} holds the shape")
        return 0

    if args.verify_plate:
        if not args.date:
            print("digest-assembly: --verify-plate needs --date", file=sys.stderr)
            return 2
        saturday = dt.date.fromisoformat(args.date)
        problems = verify_plate(saturday, pending)
        if problems:
            for problem in problems:
                print(f"digest-assembly: {problem}", file=sys.stderr)
            return 4
        spec = plate_spec(plate_spec_path(saturday, pending))
        print(f"digest-assembly: plate OK — {spec['hero_desktop']} and {spec['hero_mobile']}")
        return 0

    if args.date:
        saturday = dt.date.fromisoformat(args.date)
    else:
        saturday = next_saturday(today)
        if saturday is None:
            print(f"not due: {today.isoformat()} is a {today.strftime('%A')}; "
                  f"the letter is assembled on the Friday before it sends")
            return 3

    letter = target_path(saturday, pending)
    reflection = reflection_path(saturday, pending)

    if args.prompt:
        print(prompt(saturday, pending, today))
        return 0

    if args.check:
        if letter.exists():
            print(f"drafted: {saturday.isoformat()} {letter}")
            return 5
        if not reflection.exists():
            print(f"no reflection: {reflection}")
            return 4
        print(f"due: {saturday.isoformat()} {letter} {reflection}")
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
