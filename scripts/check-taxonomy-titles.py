#!/usr/bin/env python3
"""Taxonomy terms have one spelling and one readable title.

Two defects, found together on 17DEC26, and both invisible in a build that
reports success.

**One term, two spellings makes the build nondeterministic.** `tags: ["Rule of
Law"]` in one file and `tags: ["rule-of-law"]` in fourteen others are the same
term to Hugo, which URLizes both to `/tags/rule-of-law/` and then takes the
*display* title from whichever spelling it reads first. That order comes from a
Go map, so it varies between builds of one unchanged commit: measured on
17DEC26, three builds of `HEAD` produced `Rule of Law` twice and `Rule-of-Law`
once, in the `<title>`, the `<h1>` and the RSS channel. A build whose output
depends on map order cannot be verified by comparing two builds, which is how
this was found: a deprecation cleanup's before-and-after diff showed nineteen
changed files that had nothing to do with it.

**A hyphenated term with no title of its own renders its URL.** Hugo title-cases
the term key as one word, so `rule-of-law` became `Rule-of-Law` in the page
title, the heading and the RSS channel, and `article:tag` carried the same form.
Eleven terms were affected. The fix is a `content/<taxonomy>/<term>/_index.md`
with a `title:`, which is Hugo's own mechanism, and this gate requires one for
every hyphenated term so a new tag cannot regress it.

Run: `python3 scripts/check-taxonomy-titles.py`. Exit 0 clean, 1 for findings.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONTENT = REPO / "content"

# Hugo's default taxonomies. `series` is a front matter field here, not one.
TAXONOMIES = ("tags", "categories")


def front_matter(text: str) -> str:
    text = text.replace("\r\n", "\n")
    m = re.match(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    return m.group(1) if m else ""


def list_value(fm: str, key: str) -> "list[str]":
    """The values of a YAML list field, inline or block, quoted or bare."""
    m = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.M)
    if not m:
        return []
    rest = m.group(1).strip()
    if rest.startswith("["):
        pairs = re.findall(r'"([^"]*)"|\'([^\']*)\'', rest)
        values = [a or b for a, b in pairs]
        if values:
            return values
        # `tags: [sports, chiefs, nfl]` is valid YAML and common here; a
        # quotes-only parse returns nothing for it, which is a gate that
        # inspects nothing and reports OK (measured 17DEC26: five terms built
        # from such lists were invisible to the first version of this scan).
        return [v.strip().strip("\"'") for v in rest.strip("[]").split(",") if v.strip()]
    values = []
    for line in fm[m.end():].split("\n"):
        if not line.strip():
            continue
        mm = re.match(r"^\s*-\s*(.+?)\s*$", line)
        if not mm:
            break
        values.append(mm.group(1).strip("\"'"))
    return values


def normalize(term: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")


def collect(root: Path = CONTENT) -> "tuple[dict, int]":
    """normalized term -> {spelling: [files]} for every taxonomy, and a file count."""
    terms: "dict[str, dict[str, list[str]]]" = {t: {} for t in TAXONOMIES}
    tagged_files = 0
    for path in sorted(root.rglob("*.md")):
        fm = front_matter(path.read_text(encoding="utf-8", errors="replace"))
        if not fm:
            continue
        counted = False
        for taxonomy in TAXONOMIES:
            for value in list_value(fm, taxonomy):
                if not value.strip():
                    continue
                counted = True
                key = normalize(value)
                try:
                    shown = str(path.relative_to(REPO))
                except ValueError:      # a test fixture outside the repository
                    shown = str(path)
                terms[taxonomy].setdefault(key, {}).setdefault(value, []).append(shown)
        tagged_files += counted
    return terms, tagged_files


def term_title(taxonomy: str, key: str, root: Path = CONTENT) -> "tuple[bool, str]":
    """(has an _index.md, its title) for a term."""
    stub = root / taxonomy / key / "_index.md"
    if not stub.is_file():
        return False, ""
    fm = front_matter(stub.read_text(encoding="utf-8", errors="replace"))
    m = re.search(r'^title:[ \t]*"?(.*?)"?[ \t]*$', fm, re.M)
    return True, (m.group(1).strip() if m else "")


def check(root: Path = CONTENT) -> "tuple[list[str], int]":
    terms, tagged = collect(root)
    problems: "list[str]" = []
    distinct = 0
    for taxonomy, found in terms.items():
        for key, spellings in sorted(found.items()):
            distinct += 1
            if len(spellings) > 1:
                shown = ", ".join(
                    f"{s!r} in {len(p)} file(s), first {p[0]}"
                    for s, p in sorted(spellings.items(), key=lambda x: -len(x[1])))
                problems.append(
                    f"{taxonomy}/{key}: {len(spellings)} spellings, so the display "
                    f"title depends on map order ({shown})")
            if "-" not in key:
                continue
            has_stub, title = term_title(taxonomy, key, root)
            if not has_stub:
                problems.append(
                    f"{taxonomy}/{key}: hyphenated term with no "
                    f"content/{taxonomy}/{key}/_index.md, so it renders as its URL")
            elif not title:
                problems.append(
                    f"{taxonomy}/{key}: _index.md carries no title")
            elif "-" in title:
                problems.append(
                    f"{taxonomy}/{key}: title {title!r} still contains a hyphen")
    return problems, distinct


def main(argv: "list[str]") -> int:
    quiet = "--quiet" in argv
    problems, distinct = check()
    if problems:
        print("taxonomy titles: PROBLEMS FOUND")
        for p in problems:
            print(f"  - {p}")
    elif not quiet:
        print(f"taxonomy titles: OK — {distinct} term(s), one spelling each, "
              f"every hyphenated term titled")
    print(f"coverage: {distinct} terms")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
