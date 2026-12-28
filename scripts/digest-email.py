#!/usr/bin/env python3
"""Render a Stoic Saturday draft as the newsletter email body.

The pending draft is Markdown with frontmatter; SendFox needs one HTML string.
This does the conversion and adds the masthead the letter carries in the inbox:
the PRH monogram, the series name, and the send date. Nothing else is styled —
the body stays Pandoc's output, because the letter has to be edited in the
draft, not in a template.

    python3 scripts/digest-email.py pending/<draft>.md --out /tmp/letter.html

The monogram is `static/img/prh-logo.png` — the same artwork the books carry on
their title pages, copied from `~/texmf/tex/latex/miscImages/prh-logo.png` and
resized to 288 px — served from `www.` because the apex 301s and an email client
will not follow it.
"""

import argparse
import datetime as dt
import html
import re
import subprocess
import sys
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://www.huffmanwrites.org"
MONOGRAM = f"{SITE}/img/prh-logo.png"

# The body arrives from Pandoc as UTF-8 — curly quotes, em dashes, and every
# accented name in the letter. SendFox takes one HTML string, and a client that
# finds no charset declaration in it may fall back to Latin-1 and render
# Bolsonaro as BolsonarÃ£o. A pragma in the first bytes settles it for the
# clients that sniff, and is ignored by the ones that read a Content-Type.
CHARSET = '<meta charset="utf-8">\n'


def frontmatter(text: str) -> "tuple[dict, str]":
    if not text.startswith("---\n"):
        raise SystemExit("digest-email: the draft has no frontmatter")
    _, raw, body = text.split("---\n", 2)
    fields = {}
    for line in raw.splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip().strip('"')
    return fields, body


def send_date(fields: dict) -> str:
    stamp = fields.get("date")
    if not stamp:
        raise SystemExit("digest-email: the draft has no `date`")
    return dt.datetime.fromisoformat(stamp).strftime("%B %-d, %Y")


def masthead(date_line: str, series: str = "Stoic Saturday") -> str:
    """The inbox masthead: monogram, the series name, and the send date.

    `series` is a parameter, defaulted, because 28DEC26 sent an essay to the
    same list and a masthead reading "Stoic Saturday" over a piece about the
    bombing of Havana would have been a false label on the one line every
    reader sees first. A draft overrides it with `sendfox_series`.
    """
    return (
        '<div style="text-align:center;padding:4px 0 16px;'
        'border-bottom:1px solid #D4820A;margin-bottom:26px;">'
        f'<img src="{MONOGRAM}" width="120" height="120" alt="PRH" '
        'style="display:block;margin:0 auto 12px;border:0;outline:none;text-decoration:none;">'
        '<div style="font-family:Georgia,\'Times New Roman\',serif;font-size:15px;'
        f'letter-spacing:4px;text-transform:uppercase;color:#131E39;">{html.escape(series)}</div>'
        '<div style="font-family:Georgia,\'Times New Roman\',serif;font-size:13px;'
        f'color:#6E6E6E;margin-top:6px;">{html.escape(date_line)}</div>'
        "</div>"
    )


def body_html(markdown: str) -> str:
    try:
        done = subprocess.run(
            ["pandoc", "-f", "markdown", "-t", "html", "-"],
            input=markdown, capture_output=True, text=True, check=True,
        )
    except FileNotFoundError:
        raise SystemExit("digest-email: pandoc is not installed")
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"digest-email: pandoc failed: {exc.stderr[:200]}")
    return done.stdout


def footer(slug: str, page: "str | None" = None) -> str:
    """The link home and the unsubscribe line.

    `page` is the published path when the draft is not a digest: the Stoic
    Saturday footer points at /posts/digests/<slug>/, and an essay sent to the
    same list must point at its own page rather than at a letter that does not
    exist.
    """
    if page:
        link = f'<p><a href="{SITE}{page}">Read this on the site</a></p>\n'
    else:
        link = f'<p><a href="{SITE}/posts/digests/{slug}/">Read this letter on the site</a></p>\n'
    return (
        "\n<hr>\n"
        + link
        + '<p><a href="{{unsubscribe_url}}">Unsubscribe</a></p>\n'
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Render a Stoic Saturday draft as email HTML.")
    ap.add_argument("draft", help="pending/<draft>.md")
    ap.add_argument("--out", help="write here instead of stdout")
    ap.add_argument("--slug", help="page slug (default: the draft's filename stem)")
    args = ap.parse_args()

    path = pathlib.Path(args.draft)
    if not path.is_file():
        raise SystemExit(f"digest-email: no such draft: {path}")
    fields, body = frontmatter(path.read_text())
    slug = args.slug or path.stem
    series = fields.get("sendfox_series") or "Stoic Saturday"
    page_path = fields.get("sendfox_page") or None
    page = (CHARSET + masthead(send_date(fields), series) + body_html(body)
            + footer(slug, page_path))
    if args.out:
        pathlib.Path(args.out).write_text(page)
    else:
        sys.stdout.write(page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
