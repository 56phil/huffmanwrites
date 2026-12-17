#!/usr/bin/env python3
"""Guard against a credential that exists in more than one place and disagrees.

Why this exists. On 2026-09-24 the fal.ai key was found to fail with HTTP 401
on every documented path — the login keychain item, ~/.secrets, and the
FAL_KEY that .zshrc exports from the keychain all held the same stale value —
while a gitignored `.fal_token` at the repo root held one that worked. A
session that read the docs failed; a session that happened to know about the
dotfile succeeded. It cost time in two consecutive sessions, and neither
session could see why, because the only way to discover it was to try the key
and watch it fail.

Nothing was watching for that shape, and the shape is general: **a credential
copied into a second home drifts from the first, and nothing announces it.** A
stale copy is invisible — it has the right length, the right prefix, and the
right home; it is only wrong in a way you learn by spending it.

So this checks two things, one offline and one online:

  1. DRIFT (offline, default). For every credential with more than one home,
     resolve each home and compare by hash. Two homes that disagree is a bug
     in either case — one of them is stale and the other is about to be
     overwritten by whatever reads the stale one. A listed legacy repo-local
     file that has reappeared is reported too: the repo is not a credential
     store, and a third copy is exactly how the two-home problem starts.

  2. LIVENESS (--online). Ask the provider whether the resolved key
     authenticates. For fal.ai this is a GET on a request id that cannot
     exist: a good key answers `404 Request not found`, a stale key answers
     `401 invalid key credentials`. For SendFox it is a GET on `/lists`, which
     answers `200` for a live token and `401 Unauthenticated` for a stale one.
     Neither request creates a campaign, submits a generation, or reaches a
     reader, so both cost nothing — the point is to detect a dead key without
     spending it.

     This half is what catches the case drift cannot: on 2026-10-02 the
     SendFox keychain item and `~/.secrets` held **the same stale value** and
     agreed perfectly, so a home-comparison called it clean while a
     gitignored `.sendfox_token` did the work. The rule that catches the real
     defect is not "the homes match" but "the resolved key authenticates".

Values are never printed. Only a short SHA-256 prefix, so a finding is
comparable across runs without putting a secret in a log file.

Exit codes: 0 clean, 1 problems found, 2 the check could not run.

Usage:
  check-secrets.py                 # drift only (no network)
  check-secrets.py --online        # drift + provider liveness probes
  check-secrets.py --quiet
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SECRETS_FILE = Path.home() / ".secrets"

# The registry. One entry per credential that has a keychain home. Adding a
# credential means adding it here and nowhere else — the same rule as the
# docket registry, so a new key never means editing the runner.
#
# `legacy_repo_files` names files that once held this credential in the repo
# and must not come back. `.fal_token` and `.sendfox_token` are both listed
# because both shipped; listing them means their reintroduction fails here
# rather than waiting for the next 401.
CREDENTIALS: "list[dict]" = [
    {
        "name": "FAL_KEY",
        "keychain": "huffmanwrites-fal",
        "secrets_var": "FAL_KEY",
        "legacy_repo_files": [".fal_token"],
        "probe": "fal",
    },
    {
        "name": "OLLAMA_API_KEY",
        "keychain": "huffmanwrites-ollama",
        "secrets_var": "OLLAMA_API_KEY",
        "legacy_repo_files": [],
        "probe": None,
    },
    {
        "name": "SENDFOX_CLIENT_SECRET",
        "keychain": "huffmanwrites-sendfox",
        "secrets_var": "SENDFOX_CLIENT_SECRET",
        "legacy_repo_files": [".sendfox_token"],
        "probe": "sendfox",
    },
    {
        "name": "FIRECRAWL_API_KEY",
        "keychain": "huffmanwrites-firecrawl",
        "secrets_var": "FIRECRAWL_API_KEY",
        "legacy_repo_files": [],
        "probe": None,
    },
    {
        # Added 2026-10-28, the day CourtListener closed anonymous access to the
        # v4 search endpoint: every SITREP pack since has opened its courts
        # section with HTTP 401. The token is free and the job makes three
        # searches a day against a 125/day allowance.
        #
        # **Optional, and that is not a loophole.** The token is $0 but needs an
        # account, and without one the beat is not dark: `sitrep-pack.py` reads
        # the per-court opinion Atom feeds, which still answer anonymously, and
        # only the D.D.C. RECAP query loses coverage. So an absent token is a
        # documented configuration rather than a defect — while a token that IS
        # installed and does not authenticate is still a failure, which is the
        # half this gate exists for.
        "name": "COURTLISTENER_API_TOKEN",
        "keychain": "huffmanwrites-courtlistener",
        "secrets_var": "COURTLISTENER_API_TOKEN",
        "legacy_repo_files": [],
        "probe": "courtlistener",
        "optional": True,
    },
    {
        # Added 2026-11-02, for the Musk spending piece recorded in
        # `future-pieces/musk-midterm-spending.md`. The cycle total does not
        # exist until the Post-General reports are due 2026-12-03, and the
        # collector that will read it needs more requests than `DEMO_KEY`
        # allows — measured that day: DEMO_KEY answers `X-Ratelimit-Limit: 10`,
        # a registered key answers 200 with a limit an order of magnitude
        # larger. Three DEMO_KEY calls could not resolve two committee ids.
        #
        # Not optional: unlike the CourtListener token there is no keyless
        # fallback that produces a filing figure, and a piece sourced from
        # press tallies instead of Schedule A is the fabrication path this
        # repo treats as fatal.
        "name": "FEC_API_KEY",
        "keychain": "huffmanwrites-fec",
        "secrets_var": "FEC_API_KEY",
        "legacy_repo_files": [],
        "probe": "fec",
    },
]


def fingerprint(value: "str | None") -> "str | None":
    """A short, stable label for a secret. Never returns the secret itself."""
    if not value:
        return None
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def keychain_available() -> bool:
    """Whether this machine has a login keychain to read.

    CI runs on Linux with no keychain and no secrets, and this check has
    nothing to say there. The distinction that matters is *facility present but
    item missing* (a real problem, reported) versus *no facility at all* (CI,
    skipped) — collapsing the two would either fail every CI build for the
    right reason at the wrong time, or hide a deleted key on the Mac.
    """
    if sys.platform != "darwin":
        return False
    from shutil import which
    return which("security") is not None


def keychain_lookup(service: str) -> "str | None":
    """Read a login-keychain generic password, the documented primary home."""
    try:
        r = subprocess.run(
            ["security", "find-generic-password", "-a", os.environ.get("USER", ""),
             "-s", service, "-w"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def secrets_lookup(var: str) -> "str | None":
    """Read a variable from ~/.secrets, the documented fallback home.

    Accepts `export VAR=...` or `VAR=...`, with or without surrounding quotes.
    """
    if not SECRETS_FILE.exists():
        return None
    for line in SECRETS_FILE.read_text(errors="replace").splitlines():
        s = line.strip()
        if s.startswith("#") or "=" not in s:
            continue
        key, _, val = s.partition("=")
        if key.strip().removeprefix("export ").strip() != var:
            continue
        return val.strip().strip('"').strip("'") or None
    return None


def resolve_homes(cred: dict) -> "dict[str, str | None]":
    """Every place this credential is supposed to live, resolved to a value."""
    return {
        f"keychain:{cred['keychain']}": keychain_lookup(cred["keychain"]),
        f"~/.secrets:{cred['secrets_var']}": secrets_lookup(cred["secrets_var"]),
    }


def compare_homes(name: str, homes: "dict[str, str | None]",
                  optional: bool = False) -> "list[str]":
    """The rule, as a pure function so it can be tested without a keychain.

    Given one credential's homes and their resolved values, return the problems
    with them. Two homes that are both present must agree; a home that is
    missing leaves the documented fallback dead.

    `optional` covers a credential whose absence is a documented configuration
    rather than a defect — the CourtListener token, where the pipeline falls
    back to keyless court feeds. It drops **only** the "no value in any home"
    finding: a half-installed key (one home but not the other) and two homes
    that disagree are still problems, because those are the states that make the
    fallback dead or one copy stale.
    """
    problems = []
    present = {k: v for k, v in homes.items() if v}

    if not present:
        if optional:
            return problems
        problems.append(
            f"{name}: no value in any home "
            f"(checked {', '.join(homes)}). If this key is retired, remove its "
            f"entry from CREDENTIALS in this script."
        )
    elif len(present) == 1:
        got = next(iter(present))
        missing = next(k for k in homes if k not in present)
        problems.append(
            f"{name}: present in {got} but missing from {missing}. "
            f"The runners fall back to ~/.secrets, so the fallback is dead."
        )
    else:
        fp = {k: fingerprint(v) for k, v in present.items()}
        if len(set(fp.values())) > 1:
            detail = ", ".join(f"{k}={v}" for k, v in fp.items())
            problems.append(
                f"{name}: homes DISAGREE — one of them is stale "
                f"({detail}). Reconcile with `security add-generic-password -U` "
                f"and update ~/.secrets to match."
            )
    return problems


def check_drift(cred: dict) -> "list[str]":
    """Problems with this credential's homes, as human-readable strings.

    The rule is that the homes must agree. Two homes that differ means one is
    stale, and which one is stale cannot be told from here — so both are
    reported with their fingerprints, and the fix is to reconcile them.
    """
    problems = compare_homes(cred["name"], resolve_homes(cred),
                             optional=bool(cred.get("optional")))

    for rel in cred.get("legacy_repo_files", []):
        path = REPO / rel
        if path.exists():
            problems.append(
                f"{cred['name']}: a repo-local copy exists at {rel}. The repo is "
                f"not a credential store — this is the third copy that starts the "
                f"drift. Delete it and read the keychain."
            )
    return problems


def probe_fal(key: str, timeout: float = 20.0) -> "tuple[str, str]":
    """Ask fal.ai whether this key authenticates, without spending anything.

    A GET on a request id that cannot exist is the cheapest possible auth
    check: a live key answers 404 (the request is not found), a stale key
    answers 401. No generation is submitted, so this cannot cost money or
    produce an image — which is what makes it safe to run every week.

    Returns (verdict, detail) where verdict is ok / auth-failed / unverified.
    """
    url = ("https://queue.fal.run/fal-ai/flux/"
           "requests/00000000-0000-0000-0000-000000000000")
    req = urllib.request.Request(url, headers={"Authorization": f"Key {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return "ok", f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        if e.code == 401:
            try:
                body = json.loads(e.read().decode(errors="replace"))
                detail = body.get("detail", "")
            except (ValueError, OSError):
                detail = ""
            return "auth-failed", f"HTTP 401 {detail}".strip()
        if e.code >= 500:
            # The provider is broken, not the key. Reporting this as success
            # would be the exact shape of bug this gate exists to catch: a
            # verdict that says OK while blind to the thing it checks.
            return "unverified", f"HTTP {e.code} (provider error, key not judged)"
        # Any other 4xx means the key was accepted and the request reached the
        # API: 404 is the expected answer for a request id that cannot exist.
        return "ok", f"HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return "unverified", f"could not reach fal.ai ({e})"


def probe_sendfox(key: str, timeout: float = 20.0) -> "tuple[str, str]":
    """Ask SendFox whether this token authenticates, without sending anything.

    A GET on `/lists` is the cheapest possible auth check: a live token
    answers 200 with the account's lists, a stale one answers 401. It sends no
    campaign and touches no subscriber, so it is safe to run every week.

    One trap, learned the hard way: SendFox sits behind Cloudflare, and
    urllib's default User-Agent is answered with **HTTP 403 `error code 1010`**
    before the request ever reaches the API. Read literally that is "auth
    denied", which would report a working token as dead. So the probe retries
    with a browser User-Agent, and only a 401 from an answered request counts
    as a stale key; a bare 403 is `unverified` ("we could not look").

    Returns (verdict, detail) where verdict is ok / auth-failed / unverified.
    """
    browser_ua = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/128 Safari/537.36")
    url = "https://api.sendfox.com/lists"

    def attempt(user_agent: "str | None"):
        headers = {"Authorization": f"Bearer {key}"}
        if user_agent:
            headers["User-Agent"] = user_agent
        req = urllib.request.Request(url, headers=headers)
        return urllib.request.urlopen(req, timeout=timeout)

    try:
        try:
            with attempt(None) as resp:
                return "ok", f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            if e.code != 403:
                raise
        # 403 on the default UA is the Cloudflare wall, not a verdict.
        with attempt(browser_ua) as resp:
            return "ok", f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return "auth-failed", "HTTP 401 Unauthenticated"
        if e.code == 403:
            # Challenged both ways: we could not look. Never claim the key is
            # dead on a wall that answers every request the same way.
            return "unverified", f"HTTP {e.code} (bot challenge, key not judged)"
        if e.code >= 500:
            return "unverified", f"HTTP {e.code} (provider error, key not judged)"
        return "unverified", f"HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return "unverified", f"could not reach sendfox.com ({e})"


def probe_courtlistener(key: str, timeout: float = 20.0) -> "tuple[str, str]":
    """Ask CourtListener whether this token authenticates, reading nothing.

    One search request for a term that exists in any corpus: a live token
    answers 200, a stale or reset one answers `401 {"detail":"Authentication
    credentials were not provided."}`. Since 2026-10-28 an *anonymous* request
    answers that same 401, so this probe is the only way to tell "no key
    installed" from "the key is dead" — which is why the SITREP's courts beat
    needs this entry to exist at all.

    Spend: one request against a free account's 5/min and 125/day, with
    `page_size` deliberately absent — search ignores it, and asking for it
    spends the same request for nothing.

    Returns (verdict, detail) where verdict is ok / auth-failed / unverified.
    """
    url = ("https://www.courtlistener.com/api/rest/v4/search/"
           "?q=courtlistener&type=o")
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Token {key}",
            "User-Agent": "huffmanwrites-secrets-check/1.0 (+https://www.huffmanwrites.org)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return "ok", f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return "auth-failed", "HTTP 401 Authentication credentials were not provided"
        if e.code == 429:
            # Throttled: the token was accepted far enough to be counted, but
            # the request was not answered. Not a verdict either way.
            return "unverified", "HTTP 429 (throttled, key not judged)"
        if e.code >= 500:
            return "unverified", f"HTTP {e.code} (provider error, key not judged)"
        return "unverified", f"HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return "unverified", f"could not reach courtlistener.com ({e})"


def probe_fec(key: str, timeout: float = 20.0) -> "tuple[str, str]":
    """Ask the FEC's API whether this key authenticates, reading one row.

    One committee list request asking for a single result is the cheapest auth
    check the API offers: it reads no filing, spends one call against a
    registered key's hourly allowance, and answers 200 for a live key.

    **Both failure directions are HTTP 403, and are told apart by the body's
    error code, measured 2026-11-02:**

    - a stale or revoked key returns `403 {"error":{"code":"API_KEY_INVALID"}}`
    - no key returns `403 {"error":{"code":"API_KEY_MISSING"}}`

    A status-code-only probe would call a dead key and a missing one the same
    thing, which is the distinction this gate exists to draw. Throttling is
    `429` and is not a verdict either way.

    Returns (verdict, detail) where verdict is ok / auth-failed / unverified.
    """
    url = ("https://api.open.fec.gov/v1/committees/"
           f"?api_key={urllib.parse.quote(key)}&per_page=1")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "huffmanwrites-secrets-check/1.0 (+https://www.huffmanwrites.org)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return "ok", f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            pass
        if e.code == 403 and "API_KEY_INVALID" in body:
            return "auth-failed", "HTTP 403 API_KEY_INVALID"
        if e.code == 403 and "API_KEY_MISSING" in body:
            return "auth-failed", "HTTP 403 API_KEY_MISSING (the request carried no key)"
        if e.code == 429:
            return "unverified", "HTTP 429 (throttled, key not judged)"
        if e.code >= 500:
            return "unverified", f"HTTP {e.code} (provider error, key not judged)"
        return "unverified", f"HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return "unverified", f"could not reach api.open.fec.gov ({e})"


# Shell files that outlive a session and are read by every process this user
# starts. A literal key here is a credential in a file anything running as the
# user can read; a command substitution (`export FAL_KEY="$(kc huffmanwrites-fal)"`)
# is not one, and must not be reported as one. Measured 17DEC26: a revoked fal.ai
# key sat in ~/.zsh_history and no gate could see it, because the registry
# modelled two homes and neither was a shell file. `.zshrc` itself is the good
# case: world-readable, and it holds only the substitution.
SHELL_FILES = (
    "~/.zshrc", "~/.zprofile", "~/.zshenv", "~/.bashrc", "~/.bash_profile",
    "~/.zsh_history", "~/.bash_history",
)

# Shapes that are credentials rather than prose. Deliberately narrow: each is
# specific enough that a hit is worth reading. A shape loose enough to match an
# ordinary string would make the output noise the reader learns to skip, which is
# how a gate stops being read.
CREDENTIAL_SHAPES = (
    re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}:[0-9a-f]{32}\b"),  # fal.ai
    re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bsk-(?!ant-)[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),  # JWT
    re.compile(r"\bghp_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
)


def scan_shell_files(files=None, live=None) -> "tuple[list[str], list[str], int]":
    """Credential-shaped literals in shell files: (findings, notes, inspected).

    A literal whose fingerprint matches a credential still in use is a finding:
    that key is live, and the file is one anything running as this user can read.
    Any other literal is a note, because a rotated key in a history file is worth
    scrubbing and is not worth failing a deploy over. The secret is never
    printed, only its fingerprint, which is what `compare_homes` already does.
    """
    live = set(live or ())
    findings: "list[str]" = []
    notes: "list[str]" = []
    inspected = 0
    for raw in (SHELL_FILES if files is None else files):
        path = Path(raw).expanduser()
        if not path.is_file():
            continue
        inspected += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for shape in CREDENTIAL_SHAPES:
                for match in shape.finditer(line):
                    mark = fingerprint(match.group(0))
                    where = f"{raw}:{number}"
                    if mark in live:
                        findings.append(
                            f"{where}: a literal copy of a credential you still use "
                            f"(fingerprint {mark})")
                    else:
                        notes.append(f"{where}: a credential-shaped literal "
                                     f"(fingerprint {mark}); scrub it")
    return findings, notes, inspected


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--online", action="store_true",
                    help="also probe each key's provider to confirm it authenticates")
    ap.add_argument("--quiet", action="store_true", help="only report problems")
    args = ap.parse_args()

    if not keychain_available():
        # CI (Linux): no keychain, no ~/.secrets, nothing to check and no
        # network sweep worth making. Pass with a note rather than fail — a
        # gate that cannot run is not a gate that found something.
        if not args.quiet:
            print("secrets: skipped — no login keychain on this platform (expected in CI)")
        print("coverage: 0 credentials, 0 shell files")
        return 0

    problems: "list[str]" = []
    unverified: "list[str]" = []

    for cred in CREDENTIALS:
        cred_problems = check_drift(cred)
        problems.extend(cred_problems)

        if args.online and cred.get("probe"):
            key = (keychain_lookup(cred["keychain"])
                   or secrets_lookup(cred["secrets_var"]))
            if not key:
                if not cred.get("optional"):
                    problems.append(
                        f"{cred['name']}: nothing to probe (no value in any home)"
                    )
                continue
            prober = {"fal": probe_fal, "sendfox": probe_sendfox,
                      "courtlistener": probe_courtlistener,
                      "fec": probe_fec}[cred["probe"]]
            verdict, detail = prober(key)
            if verdict == "auth-failed":
                problems.append(
                    f"{cred['name']}: the resolved key does NOT authenticate "
                    f"({detail}). Every image-generation path will fail."
                )
            elif verdict == "unverified":
                unverified.append(f"{cred['name']}: {detail}")
            elif not args.quiet:
                print(f"  {cred['name']}: authenticates ({detail})")

    for u in unverified:
        print(f"  unverified: {u}")

    live = set()
    for cred in CREDENTIALS:
        for value in resolve_homes(cred).values():
            if value:
                live.add(fingerprint(value))
    shell_findings, shell_notes, shell_inspected = scan_shell_files(live=live)
    problems.extend(shell_findings)
    if not args.quiet:
        for note in shell_notes:
            print(f"  note: {note}")

    if problems:
        print("secrets: PROBLEMS FOUND")
        for p in problems:
            print(f"  - {p}")
        print(f"coverage: {len(CREDENTIALS)} credentials, {shell_inspected} shell files")
        return 1

    if not args.quiet:
        tail = ", keys authenticate" if args.online else ""
        print(f"secrets: OK — {len(CREDENTIALS)} credential(s) checked, "
              f"homes agree{tail}")
    print(f"coverage: {len(CREDENTIALS)} credentials, {shell_inspected} shell files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
