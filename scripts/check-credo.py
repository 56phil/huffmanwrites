#!/usr/bin/env python3
"""The credo has one wording on this site, and this gate holds it.

The site's statement is **Think clearly. Live intentionally. Love deeply.**
It had earlier forms — "Live deliberately", "Love intensely", "Love
immediately", "Love fully", "Love like there's no tomorrow" — and on
2026-09-08 the three-line display versions were standardised by hand after
"Love Immediately" survived on the credo page while the home hero, footer and
book pages already said "Love Deeply".

The residue outlived that pass by months. Measured 13DEC26: the four draft
Blue Sky pages (`content/{api,challenge,community,podcast}`) still carried
"Love Immediately" in their body copy while their own layout banners said
"Love deeply", so each page would have rendered two credos the day someone
flipped `draft = true` to `false`. Nothing could see it: the pages are drafts,
so no build contained them, and no gate reads the credo at all.

A retired variant is not a style preference to be argued with — it is the
statement of the site, published in its own footer on every page — so this
gate fails on any of them anywhere in `content/`, `layouts/`, `assets/css/`
or `data/`, drafts included.

Usage:
    python3 scripts/check-credo.py            # corpus
    python3 scripts/check-credo.py --file F   # one or more files
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Trees the site renders or ships. `scripts/` and `skills/` are excluded on
# purpose: the gate's own pattern list and the briefs that record this history
# have to be able to name the retired forms.
TREES = ("content", "layouts", "assets/css", "data")
SUFFIXES = (".md", ".html", ".css", ".yml", ".yaml", ".toml")

# Retired renderings, matched case-insensitively. Ordered longest first so a
# line reports the most specific form it carries.
RETIRED = (
    "love like there's no tomorrow",
    "live deliberately",
    "love immediately",
    "love intensely",
    "love fully",
)
RETIRED_RE = re.compile("|".join(re.escape(p) for p in RETIRED), re.I)

CANONICAL = "Think clearly. Live intentionally. Love deeply."


def corpus_files() -> list[Path]:
    out: list[Path] = []
    for tree in TREES:
        root = REPO / tree
        if not root.is_dir():
            continue
        out.extend(p for p in root.rglob("*") if p.is_file() and p.suffix in SUFFIXES)
    return sorted(out)


def scan(paths: list[Path]) -> list[str]:
    problems: list[str] = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError as exc:  # a file we cannot read is a claim about us
            problems.append(f"{path}: unreadable ({exc})")
            continue
        for n, line in enumerate(text.splitlines(), 1):
            m = RETIRED_RE.search(line)
            if m:
                rel = path.relative_to(REPO) if path.is_relative_to(REPO) else path
                problems.append(
                    f"{rel}:{n}: retired credo variant {m.group(0)!r} — "
                    f"the site's credo is {CANONICAL!r}"
                )
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", action="append", metavar="PATH",
                    help="check only this file (repeatable)")
    args = ap.parse_args()

    if args.file:
        paths = [Path(f).resolve() for f in args.file]
        missing = [p for p in paths if not p.is_file()]
        if missing:
            for p in missing:
                print(f"FAIL: no such file: {p}")
            return 2
    else:
        paths = corpus_files()

    problems = scan(paths)
    for p in problems:
        print(f"FAIL: {p}")

    print(f"coverage: {len(paths)} files")

    if problems:
        print(f"\n{len(problems)} retired credo variant(s). The site's credo is "
              f"{CANONICAL!r} — in display copy, prose, and drafts alike.")
        return 1

    print(f"OK: credo consistent across {len(paths)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
