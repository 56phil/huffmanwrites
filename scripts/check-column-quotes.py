#!/usr/bin/env python3
"""Verify the quotations in a Running Bill column against the pages it cites.

WHY THIS EXISTS. The column quotes its sources in prose — Schumer's sentence on
the Iran vote, the president's three words on the shutdown, NPR's count of the
lapses, CRS's own phrases for what a continuing resolution forbids — and every
one of those is a claim that these exact words appear at this address. No gate
read them. `check-quotes.py` audits the em-dash epigraph shape (`"quote" —
Author`), and measured on the 18DEC26 draft it reports "scanned 1 files, 0
attributions" while the piece holds four quotations; `check-quote-names.py`
deliberately checks only name details, because a general fragment sweep across
report footnotes was measured at 70 of 169 fragments missing on a correct
article. So the column's quotations were checked by a person or by nobody, and
`check-draft-freshness.py` printed that gap rather than claiming a check it had
not performed.

WHAT MAKES THIS CHECKABLE. The column is the one shape in this corpus whose
citations are machine-readable: every claim carries an inline
`([Publisher, D Month YYYY](#sources))` marker, and the `## Sources` block gives
each publisher a date and a URL. A quotation's citation is therefore the marker
on its own line, nearest to it — the marker after it when the writer cites
after the quote, which is the column's convention, and the marker before it
otherwise. That resolves to exactly the pages the line claims, which is the
difference between this and the corpus-wide sweep that was measured unusable.

WHAT IT CHECKS
  attribution  every quoted span resolves to a source line in ## Sources.
  wording      every span appears on a page that source line links, after
               whitespace, entity, tag and apostrophe folding. A span split by
               an ellipsis is checked in segments of three words or more, since
               the elided middle is not a claim about the page.
  unreadable   a page that refuses an automated client (403, 429, no answer) is
               reported as unverifiable, never as a finding. It is a claim about
               the checker, not about the source.

WHAT IT DOES NOT CHECK, AND THE VERDICT SAYS SO
  A quotation with no inline marker on its line is reported as a note, not a
  finding, and the coverage line counts it. That is the honest direction: some
  correct prose cites in the sentence before, and a gate that fails a correct
  citation is worse than one that shows a human the sentence.

Exit: 0 clean, 1 findings, 3 nothing could be read, 4 not a shape this judges
(no ## Sources).

Usage:
  python3 scripts/check-column-quotes.py --file content/posts/essays/running-bill-2026-12-18.md
  python3 scripts/check-column-quotes.py --corpus
"""

from __future__ import annotations

import argparse
import importlib.util
import pathlib
import re
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent
REPO = SCRIPTS.parent

MIN_WORDS = 3

# Quoted spans, straight or typographic. A span shorter than two characters is
# a speech mark or a stray quote, not a quotation.
QUOTED = re.compile(r"[\"\u201c]([^\"\u201d]{2,})[\"\u201d]")
ELLIPSIS = re.compile(r"\s*(?:\.\s*\.\s*\.|\u2026)\s*")
URL = re.compile(r"https?://[^\s)\]\>\"']+")
SOURCE_ITEM = re.compile(r"^\s*[-*]\s+(.+)$")
PAREN_DATE = re.compile(r"\(([^)]*)\)")

# Apostrophes and quotes vary by source without changing a word: a page renders
# `&#x27;` as a straight mark where the writer typed a curly one, and the ABC
# page carries its prose twice (HTML and an escaped JSON blob) with different
# escaping in each. Fold both sides before comparing, or a correct quotation is
# reported missing on punctuation.
_FOLD = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u2032": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"',
})

_CACHE: "dict[str, object]" = {}


def _load(name: str):
    """Load a hyphenated sibling script as a module.

    The column's shape is defined once, in check-draft-freshness.py (body_of,
    sources_block, MARKER, MONTH_NC). This gate consumes that definition rather
    than keeping a second copy of it; a marker shape that drifts between the two
    is a rule that holds only where it was written.
    """
    if name in _CACHE:
        return _CACHE[name]
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _CACHE[name] = module
    return module


def cdf():
    return _load("check-draft-freshness")


def cqn():
    return _load("check-quote-names")


def fold(text: str) -> str:
    return cqn().normalize(text.translate(_FOLD))


def trim(text: str) -> str:
    return text.strip(" .,;:!?\"'*_")


def segments(fragment: str) -> "list[str]":
    """The parts of a span that are each a claim about the page.

    `"on top of $33 million ... bringing"` claims both halves and not the
    elision, so each half of three words or more is required and a shorter one
    is not. A span with no ellipsis is one segment.
    """
    parts = [trim(fold(p)) for p in ELLIPSIS.split(fragment)]
    parts = [p for p in parts if len(p.split()) >= MIN_WORDS]
    if parts:
        return parts
    whole = trim(fold(fragment))
    return [whole] if whole else []


_NONWORD = re.compile(r"[^a-z0-9]+")


def canon(text: str) -> str:
    """Words only, so punctuation and inner quotation marks do not decide a verdict.

    Measured on the published 11DEC26 column, which the strict comparison accused
    twice, both times correctly cited:

      the BBC writes `due to "insufficient funding"` and the column quotes the
      sentence without the inner marks, because a writer quoting a sentence that
      itself quotes two words cannot reproduce them without confusion;

      the BBC writes `a 'disgrace'` and the column quotes `"a disgrace"`, which a
      literal substring test cannot see at all.

    Neither is a change of words, and a gate that fails a correct citation is
    worse than one that shows a human the sentence. Words still have to appear in
    order, so a quotation that merges two separated sentences still fails: the
    page's own attribution words fall between them.
    """
    return " " + _NONWORD.sub(" ", fold(text).lower()).strip() + " "


# A bot wall answers 200 with an interstitial, so a status code cannot tell a page
# from a page that refused. Measured 16DEC26: the Federal Register serves 1,180
# characters of "Request Access … Due to aggressive automated scraping", which the
# gate read as the article and then reported the column's correctly cited order as
# a missing quotation. A wall is a claim about the checker, never about the source.
WALL = re.compile(r"request access|just a moment|access denied|attention required|"
                  r"enable javascript and cookies|verify you are human|captcha|"
                  r"automated scraping|are you a robot", re.I)


def readable(code: str, page: str) -> bool:
    return code == "200" and bool(page) and not WALL.search(page[:600])


def present(segment: str, page: str) -> bool:
    text = fold(page)
    if segment in text:
        return True
    core = segment.strip(" .,;:!?\"'")
    if core and core in text:
        return True
    return canon(segment) in canon(page)


def source_entries(sources: "list[str]") -> "list[dict]":
    """Each ## Sources line as a publisher, a date, its link texts and its URLs."""
    out = []
    for raw in sources:
        m = SOURCE_ITEM.match(raw)
        text = m.group(1) if m else raw.strip()
        if not text:
            continue
        dm = PAREN_DATE.search(text)
        out.append({
            "publisher": re.split(r"\.\s*\(", text, maxsplit=1)[0].strip(" .*_"),
            "date": dm.group(1) if dm else "",
            "anchors": re.findall(r"\[([^\]]+)\]\([^)]+\)", text),
            "urls": [u.rstrip(".,;") for u in URL.findall(text)],
            "raw": text,
        })
    return out


def _bare_name(name: str) -> str:
    return re.sub(r"[*_`]", "", re.sub(r"^the\s+", "", name.strip(), flags=re.I)).lower()


def _day(when: str) -> "int | None":
    """A day of the month, or None. Years are stripped first.

    The first version of check-draft-freshness read "July 2026" as day twenty
    and accused a correct citation; the same trap is here, so the guard is the
    same one.
    """
    without_years = re.sub(r"\b\d{4}\b", " ", when)
    m = re.search(r"(?<![\d,])(\d{1,2})(?!\d)", without_years)
    return int(m.group(1)) if m else None


def _same_name(bare: str, candidate: str) -> bool:
    if not bare or not candidate:
        return False
    return (bare == candidate or bare.startswith(candidate)
            or candidate.startswith(bare) or bare in candidate
            or candidate in bare)


def _date_agrees(entry: "dict", month_m, day, year_m) -> bool:
    dated = entry["date"].lower()
    if month_m and month_m.group(0).lower() not in dated:
        return False
    if day is not None and not re.search(rf"(?<![\d,]){day}(?!\d)", dated):
        return False
    if year_m and year_m.group(1) not in dated:
        return False
    return True


def entry_for(entries: "list[dict]", name: str, when: str) -> "dict | None":
    """The source line a marker names, dated as the marker dates it.

    A marker may name the publisher (`[CNBC, 12 December 2026]`) or the document
    (`[Executive Order 14389, 25 February 2026]`), and the second shape is why the
    link text and the line's own trailing note are searched too — measured on the
    published 11DEC26 column, where the marker named the order and the source line
    named `Executive Office of the President` and put the order number at the end.
    Publisher and anchor matches are tried first, so an incidental mention in a
    trailing note cannot outrank the source a marker actually names.
    """
    bare = _bare_name(name)
    month_m = re.search(cdf().MONTH_NC, when, re.I)
    day = _day(when)
    year_m = re.search(r"\b(\d{4})\b", when)
    for field in ("publisher", "anchors", "raw"):
        for entry in entries:
            if not _date_agrees(entry, month_m, day, year_m):
                continue
            names = ([entry["publisher"]] if field == "publisher"
                     else entry["anchors"] if field == "anchors"
                     else [entry["raw"]])
            for candidate in names:
                if _same_name(bare, _bare_name(candidate)):
                    return entry
    return None


def candidates(body: str, line_offset: int = 0) -> "list[dict]":
    """Every quoted span in the body, with the marker on its line that cites it.

    `line_offset` makes the reported line the file's own: a body line number is
    useless to a reader looking at the draft.

    Three spans are not quotations of a source's prose and are skipped:
    frontmatter (never in the body), a span that contains or is a markdown link
    (its text is an anchor, which check-links.py --titles already compares
    against the fetched page), and anything in ## Sources.
    """
    out: "list[dict]" = []
    lines = body.split("\n")
    sources_at = next((i for i, ln in enumerate(lines)
                       if ln.strip().lower().startswith("## sources")), len(lines))
    marker = cdf().MARKER
    for i, raw in enumerate(lines[:sources_at]):
        marks = [(m.start(), m.end(), m.group(1).strip(), m.group(2).strip())
                 for m in marker.finditer(raw)]
        for m in QUOTED.finditer(raw):
            frag = m.group(1)
            if "](" in frag:
                continue
            if (m.start() > 0 and raw[m.start() - 1] == "["
                    and raw[m.end():m.end() + 2] == "]("):
                continue
            cited = None
            after = [x for x in marks if x[0] >= m.end()]
            before = [x for x in marks if x[1] <= m.start()]
            if after:
                cited = (min(after, key=lambda x: x[0])[2], min(after, key=lambda x: x[0])[3])
            elif before:
                cited = (max(before, key=lambda x: x[1])[2], max(before, key=lambda x: x[1])[3])
            out.append({"line": i + 1 + line_offset, "fragment": frag.strip(),
                        "cited": cited})
    return out


def audit_text(text: str, fetch=None, online: bool = True) -> "dict[str, object]":
    """(findings, notes, counts) for one column. `fetch` is injectable."""
    findings: "list[str]" = []
    notes: "list[str]" = []
    body = cdf().body_of(text)
    at = text.find(body)
    offset = len(text[:at].split("\n")) - 1 if at > 0 else 0
    sources = cdf().sources_block(body)
    if not sources:
        raise SystemExit(_say("no `## Sources` block, so there is nothing to "
                              "verify against", 4))
    entries = source_entries(sources)
    spans = candidates(body, offset)
    read_back = unverified = unattributed = 0

    for span in spans:
        frag, line, cited = span["fragment"], span["line"], span["cited"]
        parts = segments(frag)
        if not parts:
            notes.append(f"line {line}: `{frag}` carries no words to check")
            continue
        if not cited:
            unattributed += 1
            notes.append(f"line {line}: \"{frag[:60]}\" has no inline marker on "
                         f"its line, so nothing cites it")
            continue
        entry = entry_for(entries, cited[0], cited[1])
        if entry is None:
            findings.append(f"line {line}: marker [{cited[0]}, {cited[1]}] names "
                            f"no source in ## Sources, so its quotation cannot be "
                            f"checked")
            continue
        if not entry["urls"]:
            unattributed += 1
            notes.append(f"line {line}: [{cited[0]}] links no URL, so its "
                         f"quotation cannot be checked")
            continue
        if not online:
            unverified += 1
            continue
        pages: "list[tuple[str, str]]" = []
        walls: "list[str]" = []
        for url in entry["urls"]:
            code, page = (fetch or cqn().fetch_text)(url)
            if readable(code, page):
                pages.append((url, page))
            elif page:
                walls.append(f"{url} served \"{fold(page)[:60].strip()}\"")
        if not pages:
            unverified += 1
            why = walls[0] if walls else f"{entry['urls'][0]} did not answer"
            notes.append(f"line {line}: {why} — a wall or no answer, so the "
                         f"quotation is unverifiable, not wrong")
            continue
        read_back += 1
        missing = [p for p in parts
                   if not any(present(p, page) for _, page in pages)]
        if missing:
            # What the page serves now, read from the copy already fetched: a
            # second request for its <title> would cost a fetch per URL and can
            # be answered by the text in hand.
            served = "; ".join(
                f"{url} serves \"{fold(page)[:80].strip()}\"" for url, page in pages)
            findings.append(
                f"line {line}: MISSING from [{cited[0]}, {cited[1]}] — "
                f"\"{missing[0][:90]}\" appears on none of its pages. {served}")

    coverage = (f"coverage: {len(spans)} quotation(s); {read_back} read back; "
                f"{unverified} unverifiable; {unattributed} with no marker")
    return {"findings": list(dict.fromkeys(findings)),
            "notes": list(dict.fromkeys(notes)), "coverage": coverage,
            "spans": len(spans), "read_back": read_back}


def _say(message: str, code: int) -> int:
    print(message)
    return code


def verdict(result: "dict[str, object]") -> "tuple[int, str]":
    if result["findings"]:
        return 1, (f"{len(result['findings'])} quotation(s) do not appear where "
                   f"they are cited")
    if not result["spans"]:
        return 0, "no quotations in the piece — nothing to verify"
    if not result["read_back"]:
        return 3, ("UNVERIFIED: no page carrying a quotation could be read, so "
                   "nothing was confirmed")
    return 0, "OK — every quotation appears on the page its marker cites"


def corpus_files() -> "list[pathlib.Path]":
    return sorted((REPO / "content" / "posts" / "essays").glob("running-bill-*.md"))


def shown(path: pathlib.Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def report(path: pathlib.Path, online: bool, quiet: bool) -> "tuple[int, int, int]":
    """(spans, findings, worst_exit) for one file."""
    text = path.read_text(encoding="utf-8")
    try:
        result = audit_text(text, online=online)
    except SystemExit:
        print(f"{shown(path)}: no ## Sources block — not judged")
        return 0, 0, 0
    code, line = verdict(result)
    if not quiet:
        for note in result["notes"]:
            print(f"  note: {note}")
        for finding in result["findings"]:
            print(f"  {finding}")
    print(f"{shown(path)}: {line}")
    print(f"  {result['coverage']}")
    return result["spans"], len(result["findings"]), code


def main(argv: "list[str] | None" = None) -> int:
    ap = argparse.ArgumentParser(
        description="Verify a column's quotations against the pages it cites.")
    ap.add_argument("--file", action="append", default=[],
                    help="the column to check (repeatable)")
    ap.add_argument("--corpus", action="store_true",
                    help="every running-bill-*.md in content/posts/essays")
    ap.add_argument("--no-fetch", action="store_true",
                    help="judge attribution only; the wording is then unverified")
    ap.add_argument("--quiet", action="store_true", help="verdict lines only")
    args = ap.parse_args(argv)

    paths = [pathlib.Path(p) for p in args.file] or (
        corpus_files() if args.corpus else [])
    if not paths:
        ap.error("give --file or --corpus")
    online = not args.no_fetch
    spans = findings = 0
    worst = 0
    for path in paths:
        if not path.is_file():
            print(f"{path}: no such file")
            return 4
        s, f, c = report(path, online, args.quiet)
        spans += s
        findings += f
        worst = max(worst, c)
    print(f"quotes: {len(paths)} file(s), {spans} quotation(s), "
          f"{findings} finding(s)")
    if not online and spans:
        print("quotes: attribution only — --no-fetch read no page, so no "
              "wording was confirmed")
        return 3
    return worst


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(141)
