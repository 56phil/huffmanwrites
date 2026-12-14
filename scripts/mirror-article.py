#!/usr/bin/env python3
"""Mirror ONE published article into the SimpleBrain vault, without a model.

WHY THIS EXISTS. Until 14DEC26 the mirror was a `claude -p` session told to read
`~/SimpleBrain/translate.md` and follow the post-commit flow: copy the raw file,
write `wiki/articles/<slug>.md`, add a Recent Highlights line, move the raw copy
to `archive/`, commit. For a **published** article all five steps are mechanical —
the entry is the article body with a `# title`, an optional `### subtitle` and a
`Source:` footer, which is what every entry in the vault already looks like. What
the model added was cost and a failure mode: ~30 s per piece, and a step it
describes accurately and does not always stage (24NOV26, the archived raw copy).

Measured 14DEC26: nine hand-published summaries were missing from the vault and
mirroring them took five minutes of model calls. The same nine are seconds here.

So the default is deterministic. The model stays for the one case that is not
mechanical — an entry that already exists and must be merged rather than
overwritten — and that decision lives in `publish_simplebrain`, which owns the
session and its environment.

The vault-side contract, in the order it is checked:
  * the article is `content/posts/<section>/<name>.md` (the section is derived,
    never passed, so six callers cannot disagree with the path);
  * with `--guards` (the default): tracked, unmodified, and HEAD == `origin/main`,
    because the vault records what the site serves rather than what the working
    tree holds;
  * with `--check-live`: the page itself answers with its own title, so an article
    on `main` behind a stalled deploy is not mirrored as though published;
  * the vault has no entry for this slug (a merge is the translate step's job);
  * `wiki/index.md` carries a `# Recent Highlights` heading and is not dirty;
  * then it writes, stages exactly those three paths, and commits.

`--no-guards` is for the publish tail, which has just committed, pushed and
verified the piece itself; re-running those checks there would fetch a remote
mid-publish for no answer it does not already have.

Exit codes:
  0  mirrored (or, with --dry-run, printed what it would write)
  1  the site does not serve it, and the absence is settled (verify-published: 1)
  2  refused before writing anything, with the reason stated
  3  the site could not be read, or something failed while writing (verify-published: 3)
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOME_VAULT = Path.home() / "SimpleBrain"

SOURCE_HOST = "huffmanwrites.org"
HIGHLIGHTS = "# Recent Highlights"
# The list is pruned to this many, newest first: the flow's rule, kept here so a
# mirrored piece cannot grow it without bound while no model is reading the
# instruction that used to say so.
HIGHLIGHT_CAP = 7
ARTICLE_RE = re.compile(r"^content/posts/([^/]+)/([^/]+)\.md$")
FIELD_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$")


class Refused(Exception):
    """Nothing was written, and the reason is a fact about the input. Exit 2."""


class Failed(Exception):
    """Something broke while writing. Exit 3."""


class NotServed(Exception):
    """The site does not serve the article. Carries verify-published's code."""

    def __init__(self, rc: int, message: str):
        super().__init__(message)
        self.rc = rc
        self.message = message


def git(cwd, *args, check=True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(cwd), *args],
                       capture_output=True, text=True)
    if check and r.returncode != 0:
        raise Failed(f"git {' '.join(args)} failed: "
                     f"{(r.stderr or r.stdout).strip()}")
    return r


def split_frontmatter(text: str) -> "tuple[dict[str, str], str]":
    """(fields, body) for a Hugo file. Anything but a leading `---` block is body.

    Only single-line scalar fields are read, because `title` and `subtitle` are
    the only two this needs, and a parser that guessed at folded YAML would be a
    parser with its own bugs. A multi-line value simply does not match.
    """
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    fields = {}
    for line in text[4:end].splitlines():
        m = FIELD_RE.match(line)
        if m:
            fields[m.group(1)] = m.group(2)
    return fields, text[end + 4:].lstrip("\n")


def unquote(value: str) -> str:
    """A frontmatter scalar without its wrapping quotes.

    Titles here carry colons (`SITREP: December 14, 2026`) and are written bare,
    which is why the field is read as "everything after `title:`" rather than
    parsed as YAML.
    """
    v = (value or "").strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def entry_text(title: str, subtitle: str, body: str, section: str, slug: str) -> str:
    """The vault entry: the article, headed and attributed.

    Shape copied from what the vault already holds (`wiki/articles/<slug>.md`):
    `# title`, an optional `### subtitle`, the body verbatim, then a `---` and a
    `Source:` line naming the page a reader can open. Verbatim matters: the vault
    entry is the piece, not a summary of it, so any condensation here would be a
    claim the site does not make.
    """
    out = [f"# {title}", ""]
    if subtitle:
        out += [f"### {subtitle}", ""]
    out += [body.rstrip(), "", "---", "",
            f"Source: {SOURCE_HOST}/posts/{section}/{slug}/", ""]
    return "\n".join(out)


def highlight_line(slug: str) -> str:
    return f"- [{slug}](articles/{slug}.md)"


def insert_highlight(index_text: str, slug: str) -> str:
    """The slug's line at the top of Recent Highlights, list capped and deduped.

    Refuses when the heading is absent rather than appending a new section: the
    index is generated in part and hand-maintained in part, and inventing its
    structure from a mirror is how two writers come to disagree about it.
    """
    lines = index_text.split("\n")
    head = next((n for n, line in enumerate(lines) if line.strip() == HIGHLIGHTS),
                None)
    if head is None:
        raise Refused(f"the vault index has no '{HIGHLIGHTS}' heading; "
                      f"not inventing one")
    start = head + 1
    while start < len(lines) and not lines[start].strip():
        start += 1
    end = start
    while end < len(lines) and lines[end].startswith("- "):
        end += 1
    current = lines[start:end]
    line = highlight_line(slug)
    if line in current:          # idempotent: a re-run must not duplicate it
        return index_text
    kept = ([line] + current)[:HIGHLIGHT_CAP]
    return "\n".join(lines[:start] + kept + lines[end:])


def serve_rc(repo: Path, article: str) -> int:
    """Run the delivery check; 0 when the site serves the piece at its own title."""
    r = subprocess.run(
        [sys.executable, str(repo / "scripts/verify-published.py"),
         "--article", article],
        capture_output=True, text=True)
    return r.returncode


def mirror(repo: Path, vault: Path, article: str, *, guards: bool = True,
           check_live: bool = False, push: bool = False,
           dry_run: bool = False) -> dict:
    """Mirror one article; return a report. Raises Refused / Failed / NotServed."""
    article = article.strip()
    m = ARTICLE_RE.match(article)
    if not m:
        raise Refused(f"'{article}' is not content/posts/<section>/<name>.md, so "
                      f"the vault section cannot be derived from it")
    section, slug = m.group(1), m.group(2)
    src = repo / article
    if not src.is_file():
        raise Refused(f"no such file: {article}")

    if guards:
        if git(repo, "ls-files", "--error-unmatch", article,
               check=False).returncode != 0:
            raise Refused(f"{article} is not tracked by the site repository; "
                          f"commit it before mirroring")
        if git(repo, "status", "--porcelain", "--", article,
               check=False).stdout.strip():
            raise Refused(f"{article} has uncommitted changes; the vault mirrors "
                          f"what the site serves, not what the working tree holds")
        git(repo, "fetch", "-q", "origin", "main", check=False)
        head = git(repo, "rev-parse", "HEAD").stdout.strip()
        origin = git(repo, "rev-parse", "origin/main", check=False).stdout.strip()
        if origin and head != origin:
            raise Refused(f"HEAD is {head[:8]} but origin/main is {origin[:8]}; "
                          f"push the article first, then mirror it")

    if check_live:
        rc = serve_rc(repo, article)
        if rc == 1:
            raise NotServed(1, f"not mirroring: the site does not serve "
                               f"{article} (settled 404)")
        if rc != 0:
            raise NotServed(3, f"not mirroring: the site could not be read for "
                               f"{article} (verify-published exit {rc})")

    target = vault / "wiki/articles" / f"{slug}.md"
    index_path = vault / "wiki/index.md"
    if not vault.is_dir():
        raise Refused(f"no vault at {vault}")
    if target.exists():
        raise Refused(f"{target} already exists; merging an existing entry is the "
                      f"translate step's job, not this script's")
    if not index_path.is_file():
        raise Refused(f"no {index_path}; the vault is not in the shape this expects")

    status = git(vault, "status", "--porcelain", check=False).stdout.splitlines()
    ours = {f"wiki/index.md", f"wiki/articles/{slug}.md"}
    for line in status:
        path = line[3:].strip()
        if path in ours:
            raise Refused(f"the vault already has uncommitted changes to {path}; "
                          f"commit or discard them first")

    fields, body = split_frontmatter(src.read_text(encoding="utf-8"))
    title = unquote(fields.get("title", "")) or slug
    subtitle = unquote(fields.get("subtitle", ""))
    entry = entry_text(title, subtitle, body, section, slug)
    new_index = insert_highlight(index_path.read_text(encoding="utf-8"), slug)

    report = {
        "article": article,
        "slug": slug,
        "section": section,
        "target": str(target.relative_to(vault)),
        "entry": entry,
        "index": new_index,
    }
    if dry_run:
        return report

    (vault / "archive").mkdir(parents=True, exist_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(entry, encoding="utf-8")
    index_path.write_text(new_index, encoding="utf-8")
    # The archived copy is the published file itself, frontmatter included: it is
    # the record of what the site shipped, and the vault's provenance for the
    # entry. Written directly rather than by way of raw/, so there is no second
    # place a half-finished run can leave a copy behind.
    archive = vault / "archive" / f"{slug}.md"
    archive.write_bytes(src.read_bytes())

    paths = [f"wiki/articles/{slug}.md", "wiki/index.md", f"archive/{slug}.md"]
    git(vault, "add", "--", *paths)
    git(vault, "commit", "-q", "-m", f"wiki: translate {slug}", "--", *paths)
    if push:
        p = git(vault, "push", "-q", "origin", "HEAD", check=False)
        if p.returncode != 0:
            raise Failed(f"committed in the vault but the push failed: "
                         f"{(p.stderr or p.stdout).strip()}")
    report["commit"] = git(vault, "rev-parse", "--short", "HEAD").stdout.strip()
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", required=True,
                    help="repo-relative content/posts/<section>/<name>.md")
    ap.add_argument("--vault", default=str(HOME_VAULT),
                    help="the vault to write into (default: ~/SimpleBrain)")
    ap.add_argument("--repo", default=str(REPO), help="the site repository")
    ap.add_argument("--check-live", action="store_true",
                    help="require the page to answer before mirroring it")
    ap.add_argument("--push", action="store_true", help="push the vault afterwards")
    ap.add_argument("--no-guards", action="store_true",
                    help="skip the tracked/clean/pushed checks (the publish tail "
                         "has just made them)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print what would be written; touch nothing")
    args = ap.parse_args(argv)

    try:
        report = mirror(Path(args.repo), Path(args.vault), args.file,
                        guards=not args.no_guards,
                        check_live=args.check_live,
                        push=args.push, dry_run=args.dry_run)
    except NotServed as exc:
        print(f"mirror-article: {exc.message}", file=sys.stderr)
        return exc.rc
    except Refused as exc:
        print(f"mirror-article: {exc}", file=sys.stderr)
        return 2
    except Failed as exc:
        print(f"mirror-article: {exc}", file=sys.stderr)
        return 3

    if args.dry_run:
        print(f"would mirror {report['article']} -> {report['target']}")
        return 0
    print(f"mirrored: {report['article']} ({report['commit']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
