#!/usr/bin/env python3
"""Re-verify a draft against its sources before anyone publishes it.

WHY THIS EXISTS. A draft is written once and read later, and the gap between
the two is where citations rot: a page is re-headlined, a court posts an order,
a figure is revised. Nothing here looked at a draft inside that gap. Thursday's
draft runner checks the draft's SHAPE — plate, date, attribution, length — and
Friday's watch asks only whether the file is published. So a citation the
writer verified on Thursday could be wrong by the time a reader opened it on
Friday, with every gate green. That is the failure this checks for, and it has
already happened in this corpus: the 11DEC26 column's citations were repaired
after publication, and a SITREP's BBC anchor was followed to a re-headlined
page.

WHAT IT CHECKS
  links    every cited URL still answers, and the page's own <title> still
           carries the anchor text. This is `check-links.py --online --titles
           --file`, whose title comparison is the only check here that can see
           a link resolving to the wrong article; that check is deliberately
           non-fatal in the gate, so this one reads its lines and counts them
           as findings.
  markers  every inline ([Publisher, D Month YYYY](#sources)) names a source
           that the ## Sources block actually carries, on the date claimed.
  figures  every date-bound dollar figure is re-derived: debt from Treasury's
           own record for that day, the refund from data/running-bill.yml.
  quotes   every quotation appears on the page its inline marker cites. The rule
           lives in `check-column-quotes.py`, which this calls; the column is the
           corpus's one shape whose citations are machine-readable, so a
           quotation can be resolved to exactly the pages its line claims.

WHAT IT STILL DOES NOT CHECK
  a quotation whose line carries no inline marker. That is reported as a note
  and counted, never as a finding: some correct prose cites in the sentence
  before, and a gate that fails a correct citation is worse than one that shows
  a human the sentence.

Exit: 0 fresh, 1 findings, 3 the links could not be read at all, 4 not a shape
this can judge (no ## Sources).
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
DATA = REPO / "data" / "running-bill.yml"
FIGURES = SCRIPTS / "running-bill-figures.py"
QUOTES = SCRIPTS / "check-column-quotes.py"

MONTH = (r"(January|February|March|April|May|June|July|August|September|"
         r"October|November|December)")
MONTH_NC = (r"(?:January|February|March|April|May|June|July|August|September|"
            r"October|November|December)")

# The column's opening paragraph has one shape, and both published columns use
# it verbatim. Frames beat a general "every dollar figure must appear somewhere"
# sweep, which cannot tell a dated Treasury record from an estimate (the 18DEC26
# draft also states CBO's $1.701 trillion, which no ledger produces).
DEBT_FIRST = re.compile(rf"Public debt on {MONTH} (\d{{1,2}}), (\d{{4}}):\s*"
                        rf"\**\$([\d,]+\.\d+)\s*trillion")
DEBT_NEXT = re.compile(rf"\bOn {MONTH} (\d{{1,2}}):\s*\**\$([\d,]+\.\d+)\s*trillion")
REFUND = re.compile(rf"as of {MONTH} (\d{{1,2}}):\s*\**\$([\d,]+\.\d)\s*billion")
MARKER = re.compile(r"\(\[([^\]]+?),\s*([^\]]+?)\]\(#sources\)\)")
FRONT_DATE = re.compile(r"^date:\s*(\S+)", re.M)


class Unusable(Exception):
    """The file is not a shape this can judge. Exit 4."""


def _figures_module():
    spec = importlib.util.spec_from_file_location("running_bill_figures", FIGURES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def body_of(text: str) -> str:
    end = text.find("\n---", 4)
    return text[end + 4:] if end != -1 else text


def column_year(text: str) -> int:
    m = FRONT_DATE.search(text)
    if m:
        try:
            return int(m.group(1)[:4])
        except ValueError:
            pass
    raise Unusable("no parseable `date:` in the frontmatter")


def sources_block(body: str) -> "list[str]":
    i = body.find("## Sources")
    if i < 0:
        return []
    lines: list[str] = []
    for line in body[i:].splitlines()[1:]:
        stripped = line.strip()
        if stripped.startswith("## "):
            break
        if stripped.startswith(("- ", "* ")):
            lines.append(stripped)
    return lines


def money(text: str) -> float:
    return float(text.replace(",", ""))


def dated_figures(text: str, body: str, year: int) -> "list[tuple[str, date, str, float]]":
    """(kind, when, raw amount, value) for every date-bound figure in the column."""
    out: "list[tuple[str, date, str, float]]" = []
    for m in DEBT_FIRST.finditer(body):
        month, day, yr, amount = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
        out.append(("debt", date(yr, _month(month), day), amount, money(amount)))
    for m in DEBT_NEXT.finditer(body):
        month, day, amount = m.group(1), int(m.group(2)), m.group(3)
        out.append(("debt", date(year, _month(month), day), amount, money(amount)))
    for m in REFUND.finditer(body):
        month, day, amount = m.group(1), int(m.group(2)), m.group(3)
        out.append(("refund", date(year, _month(month), day), amount, money(amount)))
    return out


def _month(name: str) -> int:
    import datetime as dt
    return dt.datetime.strptime(name, "%B").month


def check_markers(body: str, sources: "list[str]") -> "tuple[list[str], list[str]]":
    """(findings, notes). A marker names a source and a date; both must be in
    the ## Sources line it points at.

    A marker without a date is not a finding: the column cites Plato's Republic
    with a translator's year, and refusing that shape would fail a correct
    citation, which is worse than showing a human the sentence.
    """
    findings: list[str] = []
    notes: list[str] = []
    joined = "\n".join(sources).lower()
    for name, when in MARKER.findall(body):
        bare = re.sub(r"^the\s+", "", name.strip(), flags=re.I).lower()
        if bare not in joined:
            findings.append(f"marker [{name}, {when}] names no source in ## Sources")
            continue
        # A marker's date can be "12 December 2026", "December 12", or "July
        # 2026" — the last is the DWT filing, cited by month. Read whatever is
        # there and require it, rather than assuming a day is always present.
        mon = re.search(MONTH_NC, when)
        if not mon:
            notes.append(f"marker [{name}, {when}] carries no month, "
                         f"so only its source was matched")
            continue
        without_years = re.sub(r"\b\d{4}\b", " ", when)
        day_m = re.search(r"(?<![\d,])(\d{1,2})(?!\d)", without_years)
        year_m = re.search(r"\b(\d{4})\b", when)
        month = mon.group(0).lower()
        if month not in joined:
            findings.append(f"marker [{name}, {when}] is dated away from its "
                            f"## Sources line")
            continue
        if day_m and f"{month} {int(day_m.group(1))}" not in joined:
            findings.append(f"marker [{name}, {when}] is dated away from its "
                            f"## Sources line")
            continue
        if year_m and year_m.group(1) not in joined:
            findings.append(f"marker [{name}, {when}] names a year its "
                            f"## Sources line does not carry")
    # The same citation can appear three times in a paragraph; the reader needs
    # the rule broken, not one line per repetition.
    return list(dict.fromkeys(findings)), notes


def check_figures(text: str, body: str, figures=None) -> "list[str]":
    """Re-derive every date-bound figure. `figures` is injectable so a test
    never reaches Treasury."""
    findings: list[str] = []
    year = column_year(text)
    claims = dated_figures(text, body, year)
    if not claims:
        return findings
    figures = figures or _figures_module()
    for kind, when, raw, value in claims:
        try:
            if kind == "debt":
                record, dollars = figures.fetch_debt(when.isoformat())
                actual = round(dollars / 1e12, 3)
                if record != when.isoformat():
                    findings.append(
                        f"${raw} trillion is dated {when:%B} {when.day}, but Treasury's "
                        f"first record on or after that day is {record} "
                        f"(${actual:.3f} trillion)")
                elif abs(actual - value) > 0.0005:
                    findings.append(
                        f"${raw} trillion is stated for {when:%B} {when.day}; "
                        f"Treasury reports ${actual:.3f} trillion")
            else:
                as_of, billions, _ = figures.refund_total()
                if abs(billions - value) > 0.05:
                    findings.append(
                        f"${raw} billion is stated as refunded; "
                        f"data/running-bill.yml carries ${billions:.1f} billion "
                        f"as of {as_of}")
        except (OSError, ValueError, LookupError) as exc:
            findings.append(f"could not re-derive the {kind} figure for "
                            f"{when.isoformat()}: {exc}")
    return findings


def check_links(path: Path) -> "tuple[list[str], list[str], str, bool]":
    """(findings, notes, coverage sentence, could_read)."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "check-links.py"),
         "--online", "--titles", "--file", str(path)],
        capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    findings: list[str] = []
    notes: list[str] = []
    for line in proc.stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("DEAD") or stripped.startswith("REDIRECT"):
            findings.append(stripped)
    for m in re.finditer(r"TITLE MISMATCH \((\d+)\)", out):
        findings.append(f"TITLE MISMATCH: {m.group(1)} citation(s) resolve to a "
                        f"page whose title does not carry the anchor text")
    for m in re.finditer(r"(BLOCKED|UNVERIFIED) \((\d+)\)", out):
        notes.append(f"{m.group(2)} link(s) {m.group(1).lower()} — could not be "
                     f"read, not evidence of rot")
    summary = ""
    for line in out.splitlines():
        if line.startswith("links: "):
            summary = line.strip()
    could_read = bool(summary) and "of 0)" not in summary
    if not could_read and not findings:
        return findings, notes, "links: the fetch produced no summary", False
    return findings, notes, summary or "links: unknown", True


def check_quotations(path: Path) -> "tuple[list[str], list[str], dict]":
    """(findings, notes, counts). Delegated, so the rule has one home.

    `check-column-quotes.py` owns the shape: it resolves each quotation through
    the inline marker on its line to the source line's URLs and looks for the
    words on the page. A copy of that logic here would be the copy nobody ran.
    """
    proc = subprocess.run(
        [sys.executable, str(QUOTES), "--file", str(path)],
        capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    findings: "list[str]" = []
    notes: "list[str]" = []
    for line in proc.stdout.splitlines():
        s = line.strip()
        if s.startswith("note: "):
            notes.append(s[len("note: "):])
        elif s.startswith("line ") and ("MISSING from" in s
                                        or "names no source" in s):
            findings.append(s)
    counts = {"spans": 0, "read": 0, "unverifiable": 0}
    m = re.search(r"coverage: (\d+) quotation\(s\); (\d+) read back; "
                  r"(\d+) unverifiable", out)
    if m:
        counts = {"spans": int(m.group(1)), "read": int(m.group(2)),
                  "unverifiable": int(m.group(3))}
    if proc.returncode == 4:
        notes.append("no ## Sources block, so the quotations were not checked")
    return findings, notes, counts


def review(path: Path, fetch: bool = True) -> "dict[str, object]":
    if not path.is_file():
        raise Unusable(f"no file at {path}")
    text = path.read_text(encoding="utf-8")
    body = body_of(text)
    sources = sources_block(body)
    if not sources:
        raise Unusable("no `## Sources` block, so there is nothing to verify "
                       "against")

    findings: list[str] = []
    notes: list[str] = []
    marker_findings, marker_notes = check_markers(body, sources)
    findings += marker_findings
    notes += marker_notes

    quote_counts = {"spans": 0, "read": 0, "unverifiable": 0}
    if fetch:
        link_findings, link_notes, link_summary, link_ok = check_links(path)
        findings += link_findings
        notes += link_notes
        findings += check_figures(text, body)
        figures = len(dated_figures(text, body, column_year(text)))
        quote_findings, quote_notes, quote_counts = check_quotations(path)
        findings += quote_findings
        notes += quote_notes
    else:
        # Offline is not "fresh". A run that neither fetched a page nor asked
        # Treasury has confirmed nothing, and the verdict says so rather than
        # borrowing the confidence of the online run.
        link_summary = "links: not fetched"
        notes.append("no network: neither the links, the figures nor the "
                     "quotations were verified (--no-fetch)")
        figures = 0
        link_ok = False

    markers = len(MARKER.findall(body))
    coverage = (f"coverage: {len(sources)} source line(s), {markers} inline "
                f"marker(s), {quote_counts['spans']} quotation(s), "
                f"{figures} date-bound figure(s); {link_summary}")
    quotations = (f"quotations: {quote_counts['spans']} checked, "
                  f"{quote_counts['read']} read back, "
                  f"{quote_counts['unverifiable']} behind a wall")
    return {
        "findings": findings,
        "notes": notes,
        "coverage": coverage,
        # A run that re-derived no figure has not confirmed the numbers, and a
        # column whose opening paragraph no longer holds the shape this knows
        # must not be reported as fresh.
        "could_read": link_ok and figures > 0,
        "quotations": quotations,
        "quote_counts": quote_counts,
    }


def verdict(result: "dict[str, object]") -> "tuple[int, str]":
    findings = result["findings"]
    if findings:
        return 1, f"STALE: {len(findings)} finding(s) — re-read before publishing"
    if not result["could_read"]:
        return 3, ("UNVERIFIED: the sources were not read, so nothing was "
                   "confirmed")
    counts = result.get("quote_counts") or {}
    if not counts.get("spans"):
        tail = "; the piece carries no quotations"
    elif counts.get("unverifiable"):
        tail = (f"; {counts['unverifiable']} quotation(s) sit behind a wall and "
                f"could not be checked")
    else:
        tail = "; every quotation appears on the page it cites"
    return 0, "FRESH: every citation resolves and every figure re-derives" + tail


def main(argv: "list[str] | None" = None) -> int:
    ap = argparse.ArgumentParser(description="Re-verify a draft against its sources.")
    ap.add_argument("--file", required=True, help="the draft to re-verify")
    ap.add_argument("--no-fetch", action="store_true",
                    help="no network at all: the links are not fetched and the figures "
                         "are not re-derived, so the verdict is UNVERIFIED")
    args = ap.parse_args(argv)

    try:
        result = review(Path(args.file), fetch=not args.no_fetch)
    except Unusable as exc:
        print(f"check-draft-freshness: {exc}", file=sys.stderr)
        return 4

    print(result["coverage"])
    for note in result["notes"]:
        print(f"note: {note}")
    print(result["quotations"])
    for finding in result["findings"]:
        print(f"  - {finding}")
    code, line = verdict(result)
    print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
