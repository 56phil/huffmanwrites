# Huffman Writes

The source of [www.huffmanwrites.org](https://www.huffmanwrites.org): essays, the
daily SITREP, book summaries and the weekly digest. Built with
[Hugo](https://gohugo.io) and the [PaperMod](https://github.com/adityatelange/hugo-PaperMod)
theme, published to GitHub Pages from `main`.

Two files answer most questions before this one does. `CLAUDE.md` carries the
conventions and the standard the writing is held to. `SESSION_STATE.md` records
what changed recently and why, newest first, and `SESSION_STATE_ARCHIVE.md` holds
everything older in full.

## Working on it

Hugo 0.173.0 extended, from Homebrew, is what the CI pin names and what this
machine has. The extended build is required for Dart Sass and image processing.

```bash
hugo server --buildDrafts        # preview, drafts included
hugo --gc --minify               # the production build
```

Content lives in `content/posts/` (series under `essays/`, `sitrep/`, `satire/`
and their siblings), layouts in `layouts/`, one-off tooling and scheduled jobs in
`scripts/`, and the agent-facing briefs in `skills/`.

## Gates

`scripts/check-*.py` are the gates: they refuse a build that would publish a
broken link, a missing hero, a frontmatter field a layout depends on, a retired
surface, a quotation without a checkable source, and a list of other shapes this
corpus has produced. Each prints a `coverage:` line saying what it inspected, so
a gate that stops looking fails rather than passing quietly.

`python3 scripts/test_gates.py` tests the rules those gates enforce. It runs
before the build in CI and from a pre-push hook installed once per clone:

```bash
scripts/install-hooks.sh
```

## Deployment

`.github/workflows/hugo.yml` runs on a push to `main`. The build job runs on a
self-hosted runner on this Mac, because the hosted macOS queue was the slow part;
the deploy job stays on hosted Ubuntu, thirty seconds and the one step that
publishes. What the build runner needs: Hugo 0.173.0, Python 3.15.3, Node and npm,
and GNU tar (`gtar`), which `upload-pages-artifact` uses and macOS does not ship.

The scheduled fires in that workflow queue until this machine's runner is online,
so a page dated to an hour that has not arrived is published by the next push
after that hour. The workflow's own comment on the schedule says the same thing at
more length.

## Tags

Milestone tags mark a commit that was live at a moment, not a release of anything
downloadable: `v2026.12.27T1234Z`. Reproduce that site with

```bash
git checkout v2026.12.27T1234Z && hugo
```

## License

The writing and images are Philip Huffman's, all rights reserved. The PaperMod
theme under `themes/` is MIT licensed, as its own `LICENSE` says.
