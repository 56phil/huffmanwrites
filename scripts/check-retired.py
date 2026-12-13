#!/usr/bin/env python3
"""Retired surfaces stay retired: no shop, no merchandise line.

The shop was retired in full on 2026-09-19 ("No more merchandising"): no
`/shop/` route, no storefront, no merchandise assets, no `Shop` nav item. That
decision lived in CLAUDE.md and in nobody's checker, and it decayed exactly the
way the credo did — two draft pages still sold merchandise in December:
`content/podcast/_index.md` ("Wear your commitment to the credo") and
`content/community/_index.md` ("Discounts on merchandise and events"), months
after the surface was gone. Three stylesheet comments still described a
`layouts/shop/` template. Measured 13DEC26, every gate reported OK throughout.

The rule cannot be a bare word match. The corpus legitimately contains "a
discount shop", "the gift shop", "imported merchandise" and "we shop" in
published prose, and a gate that fails a correct sentence is worse than none.
So this gate tests SHAPES, each of which can only be a live surface:

  1. a shop ROUTE or path        `/shop/`, `href="/shop/"`
  2. a shop DIRECTORY existing   content/shop, layouts/shop, static/img/shop
  3. a MERCHANDISE LABEL         a list bullet whose bold label is merchandise
  4. a CONFIG entry naming shop  any `shop` in hugo.toml
  5. a COMMENT naming a retired layout  shop/merchandise inside /* */ or <!-- -->

Prose is untouched: only comments are read inside .css and .html, only HTML
comments inside .md, and the bold-label shape needs the label markup.

Usage:
    python3 scripts/check-retired.py            # corpus
    python3 scripts/check-retired.py --file F   # one or more files
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

TREES = ("content", "layouts", "assets", "data")
SUFFIXES = (".md", ".html", ".css", ".yml", ".yaml")
CONFIG = REPO / "hugo.toml"

# Directories that must not come back.
RETIRED_DIRS = ("content/shop", "layouts/shop", "static/img/shop", "assets/img/shop")

# A shop route, never a prose use of the word.
ROUTE_RE = re.compile(r"""(?<![\w-])/shop(?:/|["')\s]|$)""")

# A bold label advertising merchandise in a list ("- **Merchandise**: …").
MERCH_LABEL_RE = re.compile(r"(?i)\*\*[^*\n]{0,40}merchandis[^*\n]{0,40}\*\*")

# Comments only: a comment naming the retired surface is stale by definition.
COMMENT_RE = re.compile(r"(/\*.*?\*/|<!--.*?-->)", re.S)
RETIRED_WORD_RE = re.compile(r"(?i)\b(shop|merchandis\w*|storefront)\b")

# Anything in the site config naming the surface.
CONFIG_LINE_RE = re.compile(r"(?i)\b(shop|merchandis\w*|storefront)\b")


def corpus_files() -> list[Path]:
    out: list[Path] = []
    for tree in TREES:
        root = REPO / tree
        if not root.is_dir():
            continue
        out.extend(p for p in root.rglob("*") if p.is_file() and p.suffix in SUFFIXES)
    return sorted(out)


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def scan(path: Path) -> list[str]:
    """Retired-surface findings for one file."""
    problems: list[str] = []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError as exc:
        return [f"{path}: unreadable ({exc})"]
    rel = path.relative_to(REPO) if path.is_relative_to(REPO) else path

    for m in ROUTE_RE.finditer(text):
        problems.append(
            f"{rel}:{line_of(text, m.start())}: shop route {m.group(0).strip()!r} — "
            "the shop was retired 2026-09-19")

    for m in MERCH_LABEL_RE.finditer(text):
        problems.append(
            f"{rel}:{line_of(text, m.start())}: merchandise label "
            f"{m.group(0)[:60]!r} — nothing is for sale; the credo is not a product line")

    if path.suffix in (".css", ".html", ".md"):
        for block in COMMENT_RE.finditer(text):
            for w in RETIRED_WORD_RE.finditer(block.group(0)):
                problems.append(
                    f"{rel}:{line_of(text, block.start() + w.start())}: comment names "
                    f"the retired surface {w.group(0)!r}")
    return problems


def scan_config() -> list[str]:
    if not CONFIG.is_file():
        return [f"{CONFIG.name}: missing — the gate cannot verify the nav"]
    problems = []
    for n, line in enumerate(CONFIG.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        m = CONFIG_LINE_RE.search(line)
        if m:
            problems.append(f"hugo.toml:{n}: config names the retired surface "
                            f"{m.group(0)!r}")
    return problems


def scan_dirs() -> list[str]:
    return [f"{d}/ exists — the shop surface was retired 2026-09-19"
            for d in RETIRED_DIRS if (REPO / d).exists()]


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", action="append", metavar="PATH",
                    help="check only this file (repeatable); skips the config and directory rules")
    args = ap.parse_args()

    if args.file:
        paths = [Path(f).resolve() for f in args.file]
        missing = [p for p in paths if not p.is_file()]
        if missing:
            for p in missing:
                print(f"FAIL: no such file: {p}")
            return 2
        problems = [p for path in paths for p in scan(path)]
        checked = len(paths)
    else:
        paths = corpus_files()
        problems = scan_dirs() + scan_config()
        for path in paths:
            problems += scan(path)
        checked = len(paths)

    for p in problems:
        print(f"FAIL: {p}")
    print(f"coverage: {checked} files")

    if problems:
        print(f"\n{len(problems)} retired-surface finding(s). The shop was retired "
              "2026-09-19 and stays retired; prose that happens to use the word is fine.")
        return 1

    print(f"OK: no retired shop surface across {checked} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
