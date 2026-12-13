#!/usr/bin/env python3
"""Every "N books" claim about this site equals the catalogue.

The home hero, the about page and the catalogue essay each state the size of
the catalogue in words — "Twelve books on Stoicism…", "I've published twelve
books", "Twelve books." — and every one of them is a hand-maintained number
that nothing compares to `content/books/`. The last time it moved, eleven to
twelve, it moved by hand across every surface (SESSION_STATE, 12DEC26), and the
only thing that would have caught a missed surface is a reader noticing.

So the claim files are declared here, the number is read from the catalogue,
and a disagreement fails. A claim file that no longer exists also fails: a
gate whose selector stopped matching is the gate that reports OK while
inspecting nothing.

Adding a page that counts the catalogue means adding it to CLAIMS. Do not
generalize this to every "N books" in the corpus — "four books" in a summary
means the author's four volumes, and a gate that fails those is worse than
none.

Usage:
    python3 scripts/check-book-count.py
    python3 scripts/check-book-count.py --books DIR --claim FILE [--claim FILE]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BOOKS = REPO / "content" / "books"

# Surfaces that state the catalogue's size. Order is only for output.
CLAIMS = (
    REPO / "layouts" / "index.html",
    REPO / "content" / "about.md",
    REPO / "content" / "posts" / "essays" / "all-my-books.md",
)

WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
}
NUMBER = "|".join(sorted(WORDS, key=len, reverse=True))
CLAIM_RE = re.compile(rf"(?i)\b(\d+|{NUMBER})\s+books\b")

FRONTMATTER_RE = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.S)
COMMENT_RE = re.compile(r"(/\*.*?\*/|<!--.*?-->)", re.S)


def catalogue_size() -> int:
    """Books are directories under content/books/ that carry an index.md."""
    if not BOOKS.is_dir():
        return 0
    return sum(1 for d in BOOKS.iterdir() if d.is_dir() and (d / "index.md").is_file())


def claims_in(path: Path) -> list[tuple[int, int, str]]:
    """(line, number, matched phrase) for every 'N books' claim in a file."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix == ".md":
        text = FRONTMATTER_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text, count=1)
        for m in COMMENT_RE.finditer(text):
            text = text[:m.start()] + "\n" * m.group(0).count("\n") + text[m.end():]
        # Re-strip after the comment pass, in case a comment sat in frontmatter.
        text = FRONTMATTER_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text, count=1)
    else:
        for m in COMMENT_RE.finditer(text):
            text = text[:m.start()] + "\n" * m.group(0).count("\n") + text[m.end():]
    out: list[tuple[int, int, str]] = []
    for m in CLAIM_RE.finditer(text):
        raw = m.group(1).lower()
        value = int(raw) if raw.isdigit() else WORDS[raw]
        out.append((text.count("\n", 0, m.start()) + 1, value, m.group(0)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--books", metavar="DIR", help="catalogue directory (default content/books)")
    ap.add_argument("--claim", action="append", metavar="FILE",
                    help="a surface that states the count (repeatable)")
    args = ap.parse_args()

    global BOOKS
    if args.books:
        BOOKS = Path(args.books).resolve()
    claims = [Path(c).resolve() for c in args.claim] if args.claim else list(CLAIMS)

    size = catalogue_size()
    if size == 0:
        print(f"FAIL: no book directories found under {BOOKS} — the gate is blind")
        print("coverage: 0 claims")
        return 1

    problems: list[str] = []
    checked = 0
    for path in claims:
        if not path.is_file():
            problems.append(f"{path}: claim file is missing — update CLAIMS in "
                            "scripts/check-book-count.py")
            continue
        found = claims_in(path)
        if not found:
            problems.append(f"{path}: states no catalogue count — update CLAIMS in "
                            "scripts/check-book-count.py")
            continue
        rel = path.relative_to(REPO) if path.is_relative_to(REPO) else path
        for line, value, phrase in found:
            checked += 1
            if value != size:
                problems.append(
                    f"{rel}:{line}: says {phrase!r} but the catalogue holds {size} "
                    f"book(s) in content/books/")

    for p in problems:
        print(f"FAIL: {p}")
    print(f"coverage: {checked} claims")

    if problems:
        print(f"\n{len(problems)} catalogue-count problem(s); the catalogue is {size}.")
        return 1

    print(f"OK: {checked} catalogue claim(s) agree — {size} books")
    return 0


if __name__ == "__main__":
    sys.exit(main())
