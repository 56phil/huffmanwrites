#!/usr/bin/env python3
"""Hold the 2026-12-23 rule: Wikipedia is not the source a claim rests on.

The rule this gate enforces, in the words it was adopted in:

    A Wikipedia article may be used to FIND the document a piece cites. It may
    not be the document. No claim in a published piece may rest on an
    encyclopedia entry as its citation, because the entry is a summary of
    sources the reader cannot see, written by authors the reader cannot name,
    and changeable after the piece is published.

The failure this prevents was measured on 2026-12-23. An essay on thirty lost
programming languages carried every independent claim it made on six Wikipedia
articles: the Self-to-HotSpot lineage, the Erlang ban, the Ada mandate, a
programming language's author's career. Every gate reported OK, because no gate
in this repo has ever looked at what a citation points AT, only that it resolves
and that its title matches its anchor. A reader who followed one citation landed
on an encyclopedia entry restating a paper the piece could have cited directly,
and one of the six had the fact subtly wrong: it gave Ericsson's reason for
banning Erlang as a preference for non-proprietary languages, where the
language's own author records the company deciding to be a consumer of software
rather than a producer.

Scope, and the three shapes that are allowed
--------------------------------------------
The gate matches `wikipedia.org`, which is a URL or a bare domain. A prose
mention of Wikipedia with no URL ("the aggregate ratings table on Wikipedia")
does not match, and must not: the Senate reports name that table in a footnote
as the thing their script reads, which is a statement about the tooling rather
than a citation a claim rests on.

Three shapes are legitimate and can be recorded in the baseline with a reason:

  * `subject`    — the article is what the sentence is about. Quoting an entry's
                   own wording, and saying that is what you are doing, is a
                   claim about the entry, not a claim resting on it.
  * `aggregator` — a table of record whose primary sources refuse automated
                   fetch. The Senate ratings table is the one case: Cook,
                   Cook Political Report's site, and RealClearPolitics all
                   answer 403 to a script, so the aggregate is what a machine
                   can read, and the footnote says so.
  * `grandfathered` — a citation that predates this rule. Recorded so the
                   corpus does not have to be rewritten in a day, and so the
                   count can only shrink.

The baseline is `scripts/primary-source-baseline.txt`, three tab-separated
columns: path, count, reason. It is a ratchet, in the same sense as
`preposition-baseline.txt` and `em-dash-baseline.txt`: a file may shed citations
freely, may never gain one, and a file that is not in the file at all may not
cite Wikipedia once.

Usage:
  check-primary-sources.py                 # report every file that cites it
  check-primary-sources.py --file <path>   # one file, with line numbers
  check-primary-sources.py --list          # counts per file
  check-primary-sources.py --check         # ratchet; exit 1 on a new or grown citation
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
CONTENT = REPO / "content"
BASELINE = REPO / "scripts" / "primary-source-baseline.txt"

# A URL or a bare domain. Not the word "Wikipedia": a footnote that names the
# table its script reads is a statement about tooling, not a citation.
PATTERN = re.compile(r"(?i)\b(?:[a-z]{2}\.)?wikipedia\.org\b")

REASONS = {"subject", "aggregator", "grandfathered"}


def rel(path: pathlib.Path) -> str:
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def content_files() -> "list[pathlib.Path]":
    if not CONTENT.is_dir():
        return []
    return sorted(CONTENT.rglob("*.md"))


def hits(path: pathlib.Path) -> "list[tuple[int, str]]":
    out = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for n, line in enumerate(text.splitlines(), 1):
        if PATTERN.search(line):
            out.append((n, line.strip()[:160]))
    return out


def load_baseline() -> "dict[str, tuple[int, str]]":
    out: "dict[str, tuple[int, str]]" = {}
    if not BASELINE.is_file():
        return out
    for line in BASELINE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        try:
            out[parts[0]] = (int(parts[1]), parts[2].strip())
        except ValueError:
            continue
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", help="audit a single file and print every hit")
    ap.add_argument("--list", action="store_true", help="counts per file")
    ap.add_argument("--check", action="store_true",
                    help="ratchet against the baseline; exit 1 on any new citation")
    args = ap.parse_args()

    if args.file:
        p = pathlib.Path(args.file)
        if not p.is_absolute():
            p = REPO / p
        if not p.is_file():
            print(f"no such file: {p}", file=sys.stderr)
            return 2
        found = hits(p)
        if not found:
            print(f"{rel(p)}: 0 Wikipedia citation(s) — OK")
            print("coverage: 1 files")
            return 0
        print(f"{rel(p)}: {len(found)} Wikipedia citation(s)")
        for n, line in found:
            print(f"  {n}: {line}")
        print("coverage: 1 files")
        return 1

    files = content_files()
    if not files:
        print("primary sources: no content files found — glob broken?",
              file=sys.stderr)
        return 2

    baseline = load_baseline()
    offenders: "list[tuple[str, int, int, str]]" = []
    total = 0
    for p in files:
        found = hits(p)
        if not found:
            continue
        key = rel(p)
        total += len(found)
        allowed = baseline.get(key, (0, ""))[0]
        if args.check:
            if key not in baseline:
                for n, line in found:
                    print(f"NEW {key}:{n}: {line}")
                offenders.append((key, len(found), 0, "not in the baseline"))
            elif len(found) > allowed:
                offenders.append((key, len(found), allowed, "grew"))
        elif args.list or True:
            mark = ""
            if args.list:
                mark = f"  (baseline {allowed})" if key in baseline else "  (UNRECORDED)"
            print(f"{key}: {len(found)}{mark}")
            for n, line in found:
                print(f"   {n}: {line}")

    if args.check:
        for key, found_n, allowed, why in offenders:
            print(f"primary-sources: {key} has {found_n} Wikipedia citation(s), "
                  f"baseline allows {allowed} ({why})")
        if offenders:
            print("primary-sources: FAILED — Wikipedia may be used to find a "
                  "source, never to be the source. Cite the document the "
                  "article summarises, or record a reasoned exception in "
                  "scripts/primary-source-baseline.txt.")
            print(f"coverage: {len(files)} files")
            return 1

    print(f"primary-sources: {total} Wikipedia citation(s) in the corpus; "
          f"baseline records {len(baseline)} file(s)")
    print(f"coverage: {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
