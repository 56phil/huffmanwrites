#!/usr/bin/env python3
"""Print the standing bill for The Running Bill.

Two figures, each dated and sourced, so that a weekly column never quotes a
number from memory. The debt comes from Treasury's own Fiscal Data API at the
moment of the run; the refund total is a static record with its own as-of date
in data/running-bill.yml, because no public feed reports it.

Usage:
    python3 scripts/running-bill-figures.py
    python3 scripts/running-bill-figures.py --json

Exit 1 when Treasury cannot be reached, with the reason on stderr. A column that
cannot state the debt says so; it does not reuse last week's figure as this
week's.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "running-bill.yml"

BASE_URL = (
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"
    "/v2/accounting/od/debt_to_penny"
)


def fetch_debt(record_date: str | None = None, latest: bool = False) -> tuple[str, float]:
    """Return (record_date, total_public_debt) for one day, or the newest day.

    A record_date asks for that exact day; Treasury publishes business days, so
    a weekend or holiday returns nothing and the caller walks back a few days.
    """
    params: list[tuple[str, str]] = [("page[size]", "1")]
    if latest:
        params.insert(0, ("sort", "-record_date"))
    else:
        # The first Treasury record at or after the date asked for: inauguration
        # day need not be a business day, and the record must not predate it.
        params.insert(0, ("filter", f"record_date:gte:{record_date}"))
        params.insert(1, ("sort", "record_date"))
    query = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params)
    url = f"{BASE_URL}?{query}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    rows = payload.get("data") or []
    if not rows:
        raise LookupError(f"no debt record on or before {record_date}")
    row = rows[0]
    return row["record_date"], float(row["tot_pub_debt_out_amt"])


def refund_total() -> tuple[str, float, str]:
    """Read the refund record from data/running-bill.yml without a YAML dep."""
    text = DATA.read_text(encoding="utf-8")
    as_of = source = ""
    amount = 0.0
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("refunds_as_of:"):
            as_of = line.split(":", 1)[1].strip().strip('"')
        elif line.startswith("refunds_billion:"):
            amount = float(line.split(":", 1)[1].strip())
        elif line.startswith("refunds_source:"):
            source = line.split(":", 1)[1].strip().strip('"')
    if not as_of or not amount:
        raise LookupError("data/running-bill.yml carries no refunds_as_of/refunds_billion")
    return as_of, amount, source


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Print The Running Bill's standing figures.")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument(
        "--base-date",
        default="2025-01-20",
        help="inauguration date; the first Treasury record on or after it is used",
    )
    args = ap.parse_args(argv)

    try:
        base_date, base = fetch_debt(args.base_date)
        now_date, now = fetch_debt(latest=True)
        refund_as_of, refund_amount, refund_source = refund_total()
    except (urllib.error.URLError, LookupError, ValueError, TimeoutError) as exc:
        print(f"SOURCE UNAVAILABLE: {exc}", file=sys.stderr)
        return 1

    added = now - base
    payload = {
        "debt_base": {"date": base_date, "dollars": base},
        "debt_latest": {"date": now_date, "dollars": now},
        "added_dollars": added,
        "added_trillions": round(added / 1e12, 3),
        "refunds": {
            "as_of": refund_as_of,
            "billions": refund_amount,
            "source": refund_source,
        },
        "generated": dt.date.today().isoformat(),
    }

    if args.json:
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0

    print(f"Public debt on {base_date}: ${base / 1e12:.3f} trillion")
    print(f"Public debt on {now_date}: ${now / 1e12:.3f} trillion")
    print(f"Added since inauguration: ${added / 1e12:.2f} trillion")
    print(
        f"IEEPA duties refunded as of {refund_as_of}: ${refund_amount:,.1f} billion"
        + (f" ({refund_source})" if refund_source else "")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
