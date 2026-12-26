#!/usr/bin/env python3
"""Watch federal dockets relevant to the site and report anything new.

Philip, 2026-09-19: "I must keep an eye on this story." (Kennedy Center.)
Philip, 2026-09-24: "I want to start following the docket for Katie Fang's
suite against AG Tod Blanch regarding the Epstein files." — the names as given
were wrong; the case is *Phang v. Blanche*, No. 1:26-cv-01417 (EGS).

Philip, 2026-10-24: "Alison Gill has a suite against the FBI seeking information
about their handling of the Epstein files. I want you add it to your docket
watch." — as with Phang, the name as given is not the caption. The plaintiff is
*MSW Media, Inc.*, Gill's company, not Gill; the defendant is the Department of
Justice, and the FBI is the component that holds the records. *MSW Media, Inc. v.
Department of Justice*, No. 1:25-cv-02518 (BAH), D.D.C., Judge Beryl A. Howell.

Philip, 2026-10-24: "What about the golf course case?" — *D.C. Preservation
League v. Department of the Interior*, No. 1:26-cv-00477 (ACR), D.D.C., Judge
Ana C. Reyes: the challenge to the East Potomac Golf Links redevelopment. It is
the same beat as Beatty (the administration remaking a Washington landmark, and
the court deciding on what record), which is why the registry carries it.

Five dockets are watched, from the same primitive and the same report:

  beatty  — Beatty v. Trump, No. 1:25-cv-04480 (CRC), D.D.C. (Kennedy Center)
  phang   — Phang v. Blanche, No. 1:26-cv-01417 (EGS), D.D.C. (Epstein Files
            Transparency Act)
  msw     — MSW Media, Inc. v. Department of Justice, No. 1:25-cv-02518 (BAH),
            D.D.C. (Epstein review training videos, FOIA)
  golf    — D.C. Preservation League v. Department of the Interior, No.
            1:26-cv-00477 (ACR), D.D.C. (East Potomac Golf Links)
  cadc    — Phang v. Blanche, D.C. Cir. No. 26-5299 (Epstein files appeal)

Each case moves in day-scale bursts, and the coverage of all of them is unreliable —
outlets conflate the Kennedy Center's two-year renovation closure with the
seven-day safety closure, and the Epstein-files coverage reports deadlines
Sullivan set by minute order that never appear in a news story. What can be
trusted is the docket. So watch the docket.

This reads the CourtListener Atom feed for each case and compares the newest
entries against stored watermarks. Two kinds of entry matter and both are
tracked:

  * ECF-numbered entries ("Entry #50"), watermarked by entry number; and
  * minute entries ("Minute entry from 2026-09-19"), which carry only an opaque
    id and no ECF number, watermarked by that id.

The split is not academic. In *Phang*, Judge Sullivan rules and sets deadlines
by minute order — the September 19 schedule for the stay motion and the order
setting the September 24 answer deadline are both minute entries — and in the
30-entry window currently served, 18 of 30 entries are minute entries. A
watcher that keyed only on "Entry #N" would silently drop every one of them,
which is the failure mode that matters most here: not a wrong report but a
missing one.

Exit codes:
  0 — nothing new (the common case; a no-op)
  0 — new material found AND the report was delivered
  2 — could not read a feed (network, or CourtListener changed shape)
  3 — new material found but delivery failed

A non-zero exit routes to scripts/alert-failure.sh via the runner, so a silent
failure to reach a docket does not look like "nothing happened" — which is the
failure mode that matters for a watch job.

Usage:
  check-docket.py                 # watch every case, update watermarks, report
  check-docket.py --case phang    # restrict to one case (repeatable)
  check-docket.py --dry-run       # report what WOULD change; touch nothing
  check-docket.py --no-update     # report but do not move the watermarks
  check-docket.py --quiet         # only report on change
  check-docket.py --status        # print watermarks and newest entries
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
STATE = REPO / "scripts" / "docket-watch-state.json"

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) huffmanwrites-docket-watch"


# --------------------------------------------------------------------------
# Registry. One entry per case. KNOWN is a map of ECF number -> one-line
# summary, so a report says what changed rather than just "entry 90 appeared".
# Kept short on purpose: this is a pointer to go read the document, not a
# substitute for reading it.
#
# CALENDAR is dates that force a fresh look regardless of whether anything is
# filed. The docket and the case calendar are different instruments and both
# matter. Past entries are kept as a record of what a date meant once it
# passed, and are marked DISCHARGED (or the like) in place.
# --------------------------------------------------------------------------
CASES: "dict[str, dict]" = {
    "beatty": {
        "case": "BEATTY v. TRUMP, 1:25-cv-04480",
        "docket_id": "72069932",
        "slug": "beatty-v-trump",
        "label": "Kennedy Center",
        "known": {
            48: "Preliminary injunction — bars effectuating the Mar 16 closure decision until the Board approves a conforming closure AND the court dissolves/modifies. STILL IN FORCE.",
            49: "Permanent injunction — the renaming is void; no signage on the building or grounds naming anyone but JFK. STILL IN FORCE.",
            50: "Memorandum opinion, Beatty v. Trump, 834 F. Supp. 3d 41 (D.D.C. 2026).",
            77: "Memo opinion & order — enjoins the renovation inscription and the Trump Plaza renaming; denies the $100M endowment plaque as unripe (60-day notice instead).",
            78: "Notice of board closure vote + Trump Truth Social statement.",
            79: "Notice of appeal -> D.C. Cir. No. 26-5322.",
            82: "Scheduling order (the Oct 16 / 23 / 27 briefing dates).",
            84: "Beatty emergency motion (staffer barred at 10:12 a.m.).",
            85: "Notice of supplemental authority (Trump 'ripped down' quote; Air Force One placard photo).",
            86: "DOJ response ('seven days, unless extended').",
            87: "Beatty reply (pretext).",
            88: "Motion to dissolve the PI (Rule 60(b)(5)) + 50-page memo.",
            89: "Renewed motion for partial summary judgment (+ Sep 18 Floca declaration, Delta Consulting report, Sep 15 board exhibits).",
            90: "Beatty reply in support of the motion to unseal the JLL Plan and Delta deck.",
            91: "DEFENDANTS' STATUS REPORT + Sep 23 Floca declaration (ECF 91-1). Closure extended to Sep 30. Says the temporary closure is a management safety measure 'separate from implementation of the Board's longer-term closure plan.'",
            92: "Notice of appearance — Mary Lyle Dohrmann for Representative Beatty. No RECAP copy in the feed, so this registry has not read it; the docket line is all that is known.",
            93: "Notice of appearance — Rosa L. Baum of the Washington Litigation Group for the plaintiff. Read: a one-page entry of appearance, filed the day the extended closure ran out. The last thing on the docket this week.",
            94: "Defendants' status report + Oct. 2 Floca declaration (94-1). The temporary closure 'remains in effect as of today' and 'continues to be reviewed on a weekly basis'; the Sept. 25 Walter P Moore report affirms the soffit-panel findings; access 'under and adjacent to the soffits' stays restricted while the emergency egress routes are reassessed; remediation of the overhead soffit panels has begun; NO reopening date.",
            95: "Plaintiff's position statement from the Oct. 1 discovery hearing. The Sept. 30 production held approximately 100 documents, 35 emails and no texts, and withheld the core financial records; Defendants refused admissions about Trump's two closure/demolition threats and asserted blanket executive privilege. Seeks a 1-2 week extension of the lift-motion schedule and bifurcation from summary judgment; gives notice of a motion to compel and a possible Rule 56(d) motion. Footnote 1: Beatty's deposition postponed by agreement.",
            96: "MOTION TO COMPEL — Beatty moves to compel documents, admissions and interrogatory answers withheld on presidential communications privilege. Five grounds: the President or a designee never invoked it; a blanket invocation is invalid; the records are held by the Kennedy Center, which is not an Article II entity; need outweighs any confidentiality interest; and Defendants waived privilege by relying on Trump-Floca communications in their own summary judgment papers. Says she has asked for nothing from the Executive Office of the President and nothing from Secretary Lutnick. Asserted privilege covers RFPs 1, 4, 6, 12, 13, 15, 38, 39, 45; ROGs 6, 13, 19; RFAs 42-44, 46, 48-51, 53-55.",
            97: "DEFENDANTS' RESPONSE TO PLAINTIFF'S DISCOVERY POSITION STATEMENT — asks the Court to close discovery 'immediately' ('Enough is enough'), or at least not to reopen it, and to grant the motion to dissolve the preliminary injunction (ECF 88) now. Says Defendants produced 'almost seven thousand pages' in a week and a half; that the FY25 ledger was produced in full but the FY26 data sits on a financial system updated at the start of FY26 and is 'neither reasonably accessible from that system nor necessarily verified'; and that executive privilege was raised after a burden objection rather than as a first move.",
            98: "PLAINTIFF'S REPLY TO DEFENDANTS' POSITION STATEMENT RESPONSE — filed the same day, reporting that Floca testified that morning that JLL sent Center management a letter on the feasibility of phased construction and that no such letter was produced. Opposes closing discovery, and reiterates the 1-2 week extension and bifurcation.",
            99: "OPINION AND ORDER on the sealing motions (ECF 65, 74). The JLL Plan is a judicial record and the Hubbard factors favour unsealing; Defendants did not meet their burden, and the sixth factor 'strongly militates toward unsealing' because Defendants introduced the plan and rely on it. Orders the Delta PowerPoint unsealed in full, and the JLL Plan unsealed subject to narrowly tailored redactions proposed by Oct. 14 with Plaintiff's response by Oct. 19. Any redactions 'must be narrowly tailored and specifically supported'.",
            100: "SEALED DOCUMENT — exhibits filed by the defendants. No RECAP copy in the feed, so this registry has not read it and cannot say what it contains.",
            101: "MOTION FOR EXTENSION OF TIME to respond to the motion to compel — two more business days, to Oct. 14. Cites Cheney on the burden the privilege itself imposes on the Executive and the depositions that occupied counsel Oct. 5-7. Quotes Plaintiff's LCvR 7(m) position: any extension 'should be accompanied by a modest 1-2-week extension of the deadline to complete discovery'.",
            102: "SUPPLEMENTAL MEMORANDUM REGARDING MOTION TO COMPEL — from Floca's Oct. 6 personal deposition and his Oct. 7 Rule 30(b)(6) deposition, where Defendants asserted privilege and instructed him not to answer on the two-year timeline, Lutnick's role, the cash position, the revenue effect of the renaming, whether Trump would withhold renovations absent his name, demolition, and the Sept. 16 closure. Reports Floca's testimony that the two-year duration was decided by Chairman Trump in his Feb. 1 Truth Social announcement and never revisited, and that JLL and Delta were both told to assume a two-year closure rather than evaluate a duration.",
            103: "ORDER on Plaintiff's discovery position statement — extends discovery two weeks, through October 23, 2026, and bifurcates briefing on the lift motion from summary judgment, with the parties to propose a revised schedule by Oct. 13. Orders FY26 financial statements sufficient to show FY26 performance, but not the full general ledger, payroll reports or all internal management reports; holds that non-privileged text messages must be produced because nothing in the scheduling order exempts a medium of communication; orders responses to the RFAs on the timing of appropriated funds; finds the withdrawn Sept. 15 renaming resolution irrelevant; and holds that documents showing the Feb. 1 announcement affected the August or September votes must be produced. Footnote 3 extends discovery to the Sept. 15 meeting as well as Aug. 13. Declines to reach executive privilege until briefing is complete. Footnote 1 calls the emergency closure a decision of the Executive Director taken over 'purported safety concerns' and says the preliminary injunction does not implicate it.",
            104: "PARTIES' PROPOSED BRIEFING SCHEDULE — two proposals, not one. Defendants would keep Oct. 16 for Beatty's opposition to the lift motion and Oct. 23 for their reply, and say 'any extension of the briefing schedule for the dissolution motion would significantly prejudice Defendants'. Plaintiff proposes Oct. 30 and Nov. 6, one week after discovery closes, and warns she would have 'no option but to move for an extension' if the Court took the government's dates. Both sides agree to defer summary judgment briefing until the lift motion is resolved; Defendants want her SJ response set two weeks after the Court rules, Plaintiff wants no SJ schedule set at all until then.",
            105: "TRANSCRIPT of the Oct. 1 scheduling conference before Judge Cooper, 48 pp., reporter Lisa A. Moreira. No RECAP copy in the feed, so this registry has not read it.",
            106: "DEFENDANTS' RESPONSE TO THE MOTION TO COMPEL — answers Beatty's five grounds in order, and the first is now moot. Attached at 106-1 is the Declaration of Joshua T. Hoyt, Deputy Assistant to the President and Deputy Counsel to the President, who at the President's direction formally invokes the presidential communications privilege over the Kennedy Center discovery. The declaration reaches 'his advisors (government and non-government)', expressly covers 'communications that do not include the President', names Secretary Howard Lutnick, and enumerates RFPs 1, 4, 6, 12, 13, 15, 23, 38, 39, 45; ROGs 5, 6, 13, 19, 21, 23; RFAs 42-44, 46, 48-51, 53-55; and passages of three deposition transcripts. The brief argues the only question left is whether the Board complied with its duties, that Plaintiff has 'far more than needed' (5 depositions, 25 interrogatories, ~6,800 pages now over 7,500, 44 RFA responses), and that the withheld material is not directly relevant. Waiver, per In re Sealed Case, reaches only 'the information specifically released'.",
            107: "SEALED DOCUMENT filed by the defendants, with a single exhibit titled 'Proposed Redactions to ECF No. 65-1' (the JLL Plan), filed on the Oct. 14 deadline ECF 99 set. No RECAP copy in the feed, so this registry has not read it and cannot say what is proposed for redaction.",
            108: "SEALED OPPOSITION filed by Plaintiff on the Oct. 19 deadline ECF 99 set for her response to the proposed JLL Plan redactions; the docket describes it as an opposition to the sealed motion for leave to file at ECF 65. No RECAP copy in the feed, so this registry has not read it and cannot say what it argues.",
            109: "NOTICE OF ERRATA — Defendants WITHDRAW the comparison of a two-year closure with a four-year phased project and the $41 million construction-cost figure resting on it from the consolidated memorandum at ECF 88-1 & 89-1, conceding both came from 'an alternate version of the report provided to the Center on August 20, 2026, which was not provided to the Board' rather than the June 8 version presented before the August 13 vote, and correct '180-page' to '160-page'. 'Defendants regret these errors.' This removes a load-bearing factual premise from the motion to dissolve the injunction.",
            110: "PLAINTIFF'S REPLY IN SUPPORT OF THE MOTION TO COMPEL — argues the Hoyt declaration does not say the President directed the privilege's INVOCATION as opposed to the declaration's submission, and that it asserts privilege 'on behalf of the Office of the President'; that the assertion remains a blanket one with no privilege-log particulars; that the privilege cannot reach Trump's acts as Chairman given the dual-hat burden of In re Sealed Case; that need overcomes it; and that Defendants waived it. Discloses that Defendants produced a JLL report dated August 20, 2026 only on October 19 — never given to the Board, confirming a phased renovation was feasible and appearing to contradict what the Board was told — and quotes a produced document: 'Q3 2028 reopening is absolute; driven by Presidential mandate.' Exhibit A accompanies it; no copy of the exhibit is in the feed.",
            111: "PLAINTIFF'S NOTICE REGARDING PRIVILEGE LOG — the log Defendants served at 5 p.m. on the last day of discovery lists nine categories of withheld Kennedy Center emails and text threads, April 23 to September 15, 2026, under presidential communications privilege. Log No. 9 is roughly 180 texts between Floca and Secretary Lutnick, May 30 to September 15; Log No. 8 is nineteen texts between Floca and Natalie Harp, eleven of them on September 15, the day of the third closure vote and the day before the building closed. Also withheld: a July 30 summary sent after an in-person meeting with the President (Log Nos. 1-2, 7), a May 29 memorandum sent the day the injunction issued (Log Nos. 5-6), and a seventeen-email thread on Honors planning (Log No. 4). Argues the log is underinclusive (it covers only communications in which Floca was involved, and nothing withheld in response to deposition questions) and that the descriptions themselves concede Trump was acting as Chairman. Asks the Court to compel production immediately.",
            112: "PLAINTIFF'S OPPOSITION TO THE MOTION TO DISSOLVE THE PRELIMINARY INJUNCTION — 51 pages. Argues the Board's process grew worse after the injunction: Delta got 60 days and was given days; the written Delta report reached trustees only on August 31, after the August 13 vote; Delta told trustees closure was needed because appropriated funds had to be spent by September 2029 when they can be spent through September 2034; Delta put phased renovation at $560 million while JLL's August 20 plan put the additional cost at $41 million and called phasing 'technically feasible', and management withheld that plan. Internal messages: 'we need to get shut' because 'we are burning money'. Asks the Court to deny the motion, to hear Floca live, and to require 30 days' notice before modifying project plans including any demolition. Footnote 20 says public reporting indicates Floca ordered the façade obscured because he feared the spectacle of removing Trump's name would 'enrage' Trump.",
            113: "SEALED MOTION FOR LEAVE TO FILE DOCUMENT UNDER SEAL filed by Plaintiff, with a single attachment described on the docket as 'Exhibit H: JLL Aug. 2026 Comprehensive P[lan]'. No copy is in the feed, so this registry has not read it; the brief at ECF 112 cites Exhibit H for the $41 million phased-renovation premium and the 'technically feasible' finding.",
            114: "PLAINTIFF'S REQUEST FOR LEAVE TO PRESENT LIVE TESTIMONY — asks to call Floca for up to 90 minutes at the hearing on the motion to dissolve, under Rule 43(c) and LCvR 65.1(d), on the Center's finances, the origin of the two-year closure, the information withheld from the Board, and management's role in shaping Delta's work. Notes Defendants produced the August 20 JLL plan and the shaping text messages only after Floca's depositions, and that the Court heard Floca live and assessed his credibility in the East Potomac case. Quotes Defendants' opposition: live testimony would be 'duplicative of extensive record evidence'.",
            115: "DEFENDANTS' REPLY IN SUPPORT OF THE MOTION TO DISSOLVE THE PRELIMINARY INJUNCTION — 26 pages, with a Nov. 6 Floca declaration, an exhibit to it, and the Jankowski declaration and exhibits. Argues the JLL August 20 plan itself 'recommends the two-year closure approach as the most responsible stewardship of the congressional appropriation'; says Plaintiff compared JLL's $41 million construction overrun, in a scenario with no venue or office improvements, against Delta's $303 million all-in shortfall, and that the direct comparison is JLL's roughly $100 million; puts an all-in four-year JLL project at about $360 million against Delta's about $566 million; says Delta used the statute's own 'available through September 30, 2029' language; and defends the safety record with the Sept. 3 Walter P Moore draft, the roughly 2,500-pound soffit panels, and a roughly 150-pound section of Grand Foyer ceiling that fell into a public passageway. Reports that Floca told staff last week the Center had finalized its safety review and would plan 'a phased approach to occupancy' opening the Hall of States, Hall of Nations and Roof Terrace Level. On privilege: says Plaintiff's only argument about the withheld communications concerns Lutnick's influence on Delta, and notes her Nov. 3 statement at the status conference that privileged documents are core to her case.",
            116: "PLAINTIFF'S MOTION FOR LEAVE TO FILE A SUR-REPLY (Nov 9) — three pages, limited to a subset of the new evidence and arguments Defendants raised for the first time in the reply at ECF 115, including the new exhibits at 115-1 and 115-2. Says she has not been able to contest what the reply presented because the motion to dissolve was filed before discovery. Defendants oppose, per the motion's own LCvR 7(m) certification.",
            117: "DEFENDANTS' RESPONSE opposing the motion for leave to file a sur-reply (Nov 10). No order on ECF 116 appears in the feed.",
            118: "DEFENDANTS' CONSENT MOTION for a one-day extension to file their position statement, to November 13 (Nov 12). The parties' counsel were affected by an Outlook email outage that day, as Plaintiff's statement at ECF 119 notes.",
            119: "PLAINTIFF'S STATEMENT in response to the Court's Nov. 4 minute order on the discovery disputes. Says the Court can deny the motion to dissolve without resolving the presidential-communications privilege but cannot grant it without doing so, because the withheld material goes to the motion itself; puts the withheld communications at '180 messages between Howard Lutnick and Matthew Floca' plus deposition answers; narrows her challenge to the presidential-communications privilege alone, dropping attorney-client and work-product objections; and proposes a sequence — rule on the logged documents before November 19, require Floca to testify at the hearing on what is not privileged, then resolve oral-communication objections question by question.",
            120: "DEFENDANTS' POSITION STATEMENT, filed November 13 in place of the joint submission the Nov. 4 minute order contemplated. Says no further briefing and no in camera review are needed, that the privilege-log entries are enough, and that Plaintiff's only argument about withheld communications bearing on the motion concerns Secretary Lutnick's influence on Delta. Supplies additional detail on the Lutnick deposition questions (one conversation on being 'brought in'; about two between May and September on the Center's relationship with the Foundation; none about the President's public statements) and declines to describe the questions about communications with the President, listing all of them, on the ground that confirming the absence of one set would confirm the presence of another.",
            121: "DEFENDANTS' NOTICE OF EX PARTE LODGING (Nov 20) of the documents withheld solely on presidential-communications grounds, delivered for in camera review per the Nov 17 minute order. Retains attorney-client redactions; the email and text threads run from May 29, 2026 through service of the plaintiff's written and document discovery requests on September 23, 2026; reserves the right to seek further redaction of non-responsive material if disclosure is ordered, citing In re Sealed Case, 121 F.3d 729, 745 (D.C. Cir. 1997).",
            122: "TRANSCRIPT of the November 3, 2026 status conference before Judge Cooper, 48 pages, issued and entered December 2 (court reporter Lisa A. Moreira). No RECAP copy in the feed.",
            123: "TRANSCRIPT of the November 19, 2026 motion hearing before Judge Cooper, 113 pages, issued and entered December 2 (court reporter Lisa A. Moreira). No RECAP copy in the feed; the memorandum opinion quotes it throughout, including counsel's statement that 'if the Court granted the government's motion, the understanding, then, is that the Center would proceed expeditiously to shutting down the main building of the Center for two years' (Hr'g Tr. 40:5-8).",
            124: "ORDER (Dec 4, 2026) — GRANTS IN PART Defendants' motion to dissolve the preliminary injunction. The May 29, 2026 injunction is DISSOLVED to the extent it prohibits implementation of the Board's September 15, 2026 resolution regarding closure of the Center's main building. All other aspects of the injunction remain in place, including the bar on renaming.",
            125: "MEMORANDUM OPINION (Dec 4, 2026), 47 pages, accompanying ECF 124. Finds a significant change in factual conditions since May (the JLL master plan, the Delta report, the August and September closure votes, and the September 4 ceiling collapse), the risks that led to the injunction ameliorated, and continued enforcement detrimental to the public interest; the Board 'has now satisfied' the minimum requirements of law. Does not resolve the fiduciary-duty closure claim on the merits, does not decide executive privilege (the in camera review is ongoing), and leaves the separate renaming appeals at Nos. 26-5224 and 26-5322 untouched.",
        },
        "calendar": [
            ("2026-09-23", "DISCHARGED — status report + sworn declaration filed as ECF 91 / 91-1. Discovery requests and deposition notices due. The 'seven-day' closure window expired and was extended."),
            ("2026-09-26", "NSO's first concert of its exile season (six DMV venues)."),
            ("2026-09-30", "PASSED and SUPERSEDED — the Sept. 23 closure extension ran out on this date, and ECF 94 (Oct. 2) records that the closure 'remains in effect as of today' and 'continues to be reviewed on a weekly basis', with no reopening date set. Discovery responses were also due on this date (ECF 82)."),
            ("2026-10-06", "DISCHARGED — Defendants' response to Plaintiff's discovery position statement filed as ECF 97, with Plaintiff's reply at ECF 98 the same day."),
            ("2026-10-08", "The Board's own extended deadline to carry out two parts of its August 13 resolution: the inscribed recognition of President Trump, and the 'President Donald J. Trump Plaza' naming of the site and grounds. The Board vowed September 8 and extended to this date (ECF 77, citing the notice at ECF 71). ECF 77 holds that at least two of the three August 13 actions violate the court's order. PASSED — nothing in the week's filings records whether the Board acted."),
            ("2026-10-09", "SUPERSEDED — discovery did not close. ECF 103 extended the period two weeks, through October 23, 2026, and bifurcated briefing on the lift motion from summary judgment."),
            ("2026-10-13", "DISCHARGED — the parties filed their competing proposals as ECF 104."),
            ("2026-10-14", "DISCHARGED, and the day the case moved. Defendants' response to the motion to compel was filed as ECF 106, with the Declaration of Joshua T. Hoyt at 106-1; the proposed narrowly tailored redactions to the JLL Plan were filed under seal as ECF 107. The Court also issued its Revised Scheduling Order this day (see below)."),
            ("2026-10-14", "REVISED SCHEDULING ORDER (minute order, modifying ECF 82) — Plaintiff's opposition to the motion to dissolve or vacate the preliminary injunction due October 30, 2026; Defendants' reply due November 6, 2026; and briefing on the summary judgment motion STAYED until the Court resolves the lift motion, with that schedule to be set later."),
            ("2026-10-16", "SUPERSEDED — by the Oct. 14 Revised Scheduling Order, which replaced this date with October 30. Was: Plaintiff opposition + cross-motion for summary judgment."),
            ("2026-10-19", "DISCHARGED — Plaintiff's sealed opposition to the sealing motion at ECF 65 was filed as ECF 108 on this deadline. No public copy. The same day, per ECF 110, Defendants produced the August 20, 2026 JLL report in discovery."),
            ("2026-10-21", "DISCHARGED — Plaintiff's reply in support of the motion to compel filed as ECF 110, with Exhibit A, the same day Defendants filed their Notice of Errata at ECF 109 withdrawing the phased-renovation comparison and the $41 million figure from ECF 88-1 & 89-1."),
            ("2026-10-23", "PASSED — discovery closed, as extended by ECF 103. Productions are not docketed, so the docket cannot show what was produced on the final day."),
            # 2026-10-27 (plaintiff's summary judgment reply) was superseded by
            # the Oct. 14 Revised Scheduling Order and is deleted rather than
            # kept as a record: this list is what raises the deadline alert, and
            # a superseded date still in it fires a banner on a day the docket
            # has nothing due. The Oct. 14 entry above records the replacement.
            ("2026-10-30", "DISCHARGED — Plaintiff's opposition to the motion to dissolve or vacate the preliminary injunction was filed as ECF 112, with the live-testimony request at ECF 114 and the sealed JLL Plan at ECF 113. The same day's minute order set a status conference on the motion to compel for November 3."),
            ("2026-11-03", "Status conference on Plaintiff's motion to compel (ECF 96), 11:00 a.m. in Courtroom 27A, in person, before Judge Cooper (Oct. 30 minute order). This is the motion to compel, not the motion to dissolve; no hearing is set on the lift motion."),
            ("2026-11-06", "DISCHARGED — Defendants' reply in support of the motion to dissolve the preliminary injunction was filed as ECF 115, with a Nov. 6 Floca declaration and the Jankowski declaration."),
            ("2026-11-12", "DISCHARGED differently — the Nov. 4 minute order required ONE joint submission by this date identifying the disputed objections and privilege assertions. Two separate statements were filed instead: Plaintiff's on November 12 as ECF 119, and Defendants' on November 13 as ECF 120, under a one-day extension (ECF 118)."),
            ("2026-11-19", "DISCHARGED — the motion hearing was held before Judge Cooper; oral argument was submitted and the motion taken under advisement, with an order forthcoming. The Court had denied the live-testimony request on Nov 17 and ordered in camera production of the documents withheld solely on presidential-communications grounds by Nov 20."),
            ("2026-11-20", "DISCHARGED — Defendants lodged the withheld documents for in camera review as ECF 121, retaining attorney-client redactions."),
        ],
    },
    "phang": {
        "case": "PHANG v. BLANCHE, 1:26-cv-01417",
        "docket_id": "73246595",
        "slug": "phang-v-blanche",
        "label": "Epstein files (Phang v. Blanche)",
        "known": {
            1: "Complaint — APA challenge to the Justice Department's withholding, redacting, and non-disclosure of Epstein records under the Epstein Files Transparency Act (EFTA), Pub. L. 119-38. Judge Emmet G. Sullivan.",
            9: "Plaintiff's application for a preliminary injunction, on a limited list of apparent EFTA violations.",
            15: "PRELIMINARY INJUNCTION ORDER (June 25) — largely adopting Plaintiff's proposed order, which Defendant never addressed: by July 2, produce or show cause on the listed Bates-numbered emails (sender/recipient names unredacted) and DOJ documents (co-conspirator names unredacted); produce or show cause on the underlying FBI interview notes behind four FD-302 reports; initiate foreign-language review and notice; publish or show cause on the EFTA § 2(c)(2) redaction log.",
            16: "Memorandum opinion granting the preliminary injunction. Phang v. Blanche, 2026 WL 1831251 (D.D.C. 2026).",
            19: "Defendant's response to the order to show cause — says redactions are victims' names and law-enforcement email addresses, and that it did not review foreign-language documents because first-level reviewers could not assess responsiveness.",
            20: "Plaintiff's response + motion to enforce.",
            22: "Defendant's reply.",
            23: "Order requiring Defendant to submit unredacted copies to the Court for in camera review, with documentation supporting its 'victim' representation.",
            25: "Notice of compliance — Defendant timely submitted the in camera materials (July 30).",
            27: "Plaintiff's motion to compel an Answer and to produce the Administrative Record.",
            28: "Defendant's motion to stay all filing deadlines nunc pro tunc pending the PI motion, and to set a briefing schedule.",
            29: "Order scheduling the August 13 status hearing.",
            32: "Plaintiff's proposed order (the 'interim step': a declaration explaining what is being submitted and when).",
            34: "Hearing transcript (Aug 13). Defendant: the handwritten notes were withheld because 'the determination had been made that the handwritten notes were duplicative'. On the § 2(c)(2) Federal Register log, counsel could say only that publication was 'forthcoming'.",
            35: "Notice of appeal of the PI order -> D.C. Cir. No. 26-5299 (docketed Aug 25).",
            37: "Defendant's response to the proposed order — claims it published the EFTA § 2(c)(2) written justification in the Federal Register that day (Aug 27).",
            39: "Notice of withdrawal of appearance.",
            40: "Plaintiff's response to ECF 37.",
            42: "MEMORANDUM OPINION AND ORDER — grants the motion to compel; DENIES the motion to stay deadlines. Defendant's Answer was due June 26 and he never moved for an extension; the Court allows a late Answer but refuses a late motion to dismiss, which Defendant has conceded. Answer due 9/24; certified list of the Administrative Record due 10/1; Administrative Record produced to Plaintiff by 10/15.",
            43: "MEMORANDUM OPINION AND ORDER on the parties' responses to the June 25 PI Order. Discharges the show-cause orders as to five documents (including the draft SDNY indictment, marked 'OLD Draft', and the two Privacy Act email-address redactions); finds Defendant provided NO documentation that the redactions in EFTA01187999, EFTA02504630 and EFTA01022356 are victims' names, and orders in camera documentation by 9/24 at 11:00 am; orders the underlying FBI interview notes in redacted AND unredacted form by 9/24 at 11:00 am; orders Defendant to initiate foreign-language review and give notice by 9/24; DISCHARGES the § 2(c)(2) show-cause order, leaving the adequacy of the Section 3 Report for later proceedings.",
            44: "Notice of appeal of the September 16 Order -> D.C. Cir. No. 26-5334 (docketed Sept 21).",
            45: "Transmission of the Notice of Appeal to the D.C. Circuit (no fee — filed by the government).",
            46: "DEFENDANT'S MOTION FOR A PARTIAL STAY PENDING APPEAL — asks the Court to stay the portion of the September 16 Order requiring him to initiate review and production of foreign-language EFTA materials and certify by 9/24. Filed Friday Sept 18 at 8:45 pm, requesting a ruling by Monday 5:00 pm; signed by the Associate Attorney General's office.",
            47: "Plaintiff's memorandum in opposition to the partial stay.",
            48: "Defendant's reply — asks the Court to rule by 8:00 pm Sept 21.",
            49: "ORDER DENYING the partial stay — on the merits, and independently under Local Civil Rule 7(m): Defendant did not confer with Plaintiff before filing (motion filed 8:45 pm Friday, ruling demanded over Yom Kippur) and the rule's violation 'is, on its own, reason to deny'. The Court notes Defendant never responded to the merits of the PI motion and did not address the proposed order. BUT it TEMPORARILY STAYS the foreign-language-review portion so Defendant may move for a stay in the D.C. Circuit, and orders a joint Notice within three days of the circuit's ruling.",
            50: "DEFENDANT'S ANSWER TO THE COMPLAINT — filed on the court-ordered deadline. Denies most allegations as legal conclusions; admits the EFTA is a public-disclosure law requiring the Attorney General to make certain records public; says no files were withheld or redacted on 'national defense or foreign policy' grounds; and asserts the Department 'has complied with the law and produced millions of pages of records'.",
            51: "Motion for leave to postpone the certified list of the Administrative Record (due Oct. 1) until the Rule 12(c) motion is resolved. Says Phang 'has attempted to circumvent the Freedom of Information Act' by suing under a statute that 'does not otherwise provide a private cause of action'; that 'there are no material facts in dispute'; and that the record is already public on the DOJ Epstein Library and the FBI Vault.",
            52: "Motion for judgment on the pleadings under Rule 12(c), with a memorandum in support at 52-1. Asks the court to decide the case on the pleadings alone: no discovery, no Administrative Record, no factual development.",
            54: "DEFENDANT'S NOTICE OF COMPLIANCE with ECF 43, filed on the Oct. 5 noon deadline. Hard copy was hand-delivered to Chambers at 10:43 am on Sept. 24. Says the three disputed name and email redactions rest on counsel's representation for victims, and that the handwritten notes are duplicative of the typed FD-302s already on the Epstein Library, with 2021 SDNY emails describing collection efforts.",
            55: "PLAINTIFF'S RESPONSE IN OPPOSITION to the motion to postpone the Administrative Record (ECF 51). Argues the record is necessary, that the Rule 12(c) motion poses factbound questions and relies on documents outside the Complaint while denying her the full record, that the postponement motion violates the Court's standing order (filed the day of the deadline, after close of court, with no agreed alternative dates), and that it relitigates what ECF 42 already decided. Asks the Court to order the certified list immediately and the record by October 15.",
            56: "PLAINTIFF'S UNOPPOSED MOTION TO EXTEND her deadline to respond to the Rule 12(c) motion (ECF 52), currently Oct. 15. Asks for 30 days after the record is produced if the postponement motion is denied, or 14 days after the ruling if it is granted.",
            57: "ORDER on the in camera review. DISCHARGES the show-cause orders as to the three disputed name and email redactions and as to EFTA02858495: Defendant's documentation was adequate. Orders Defendant to submit the underlying handwritten FBI interview notes behind EFTA01245620, EFTA02858481 and EFTA02858491 in REDACTED versions, 'as required by the Epstein Files Transparency Act', by 12:00 pm on October 16, 2026. A second request: the Sept. 16 order asked for redacted and unredacted versions and Defendant supplied only the unredacted ones.",
            58: "DEFENDANT'S REPLY in support of postponing the certified list of the Administrative Record. Reads the Court's standing order as covering briefs and hearing dates rather than a motion filed concurrently with a Rule 12(c) motion ('different in nature'), and on filing at 9:18 p.m. on the deadline says 'the deadline is the end of the day unless the Court orders otherwise'. Argues an Administrative Record is the wrong vehicle for testing redactions (a Vaughn index is, and in camera review can stand in for one), that four decisions in this District allowed waiver of LCvR 7(n), and that the Government 'has already disclosed all disclosable information that could conceivably go in an Administrative Record'. Reserves the jurisdictional point: it 'in no way waives the argument that the Court lacks jurisdiction to engage in such a review'.",
            62: "JOINT NOTICE on recommendations for further proceedings, filed under ECF 49's requirement of a notice within three days of the Circuit's ruling. The Government reports that it 'has begun its review of records that were previously tagged as foreign language documents', proposes another update in 30 days, asks the Court not to order production within a set timeframe, and expressly rejects the allegations of past noncompliance. Plaintiff asks for a Nov. 27, 2026 review deadline, rolling production, answers to four baseline questions by Nov. 6, weekly status updates with six counts, and immediate notice if the deadline cannot be met. Exhibit A is the email exchange between counsel.",
            63: "NOTICE OF PROPOSED ORDER — one page, submitting the proposed order described in the joint notice at ECF 62. The proposed order is an attachment and is not in the feed.",
            59: "DEFENDANT'S NOTICE OF COMPLIANCE with ECF 57 — a binder hand-delivered to chambers at 10:55 a.m. on Oct. 16 holding the redacted handwritten notes behind EFTA01245620, EFTA02858481 and EFTA02858491. Explains why the redacted copies did not exist on Sept. 24: the notes were deemed duplicative of the typed FD-302s already on the library, and the EFTA 'does not require the production of duplicative records'. Warns the redaction work 'should not be taken as a representative sample of what could be done' at scale, and asks the Court to STAY any order requiring production so the Government may seek appellate review.",
            60: "REQUEST FOR LEAVE TO FILE — a non-party, Eugene Gibbs-Squires, seeks leave to file a motion to clarify. The clerk's reason line reads 'Filer is not a party to the case.' No RECAP copy in the feed. A filing by a non-party that touches none of the questions before the Court.",
            61: "REQUEST FOR LEAVE TO FILE — the same non-party seeks leave to file a motion for an order, with one exhibit. The clerk's reason line again reads 'Filer is not a party to the case.' No RECAP copy in the feed.",
            64: "ORDER on the in camera review of the October 16 submission. Orders Defendant to PUBLISH in the Epstein Library the underlying handwritten FBI interview notes behind the FD-302 reports bearing Bates numbers EFTA01245620, EFTA02858481 and EFTA02858491, redacted as the EFTA requires and consistent with the January 4, 2026 Attorney Review Protocol, within fourteen days, with a Notice of Compliance on the docket within 24 hours of publication. Declines to stay the order, giving fourteen days instead so Defendant can seek a stay in the D.C. Circuit; if it moves for a stay and expedited review before the period runs, the order is temporarily stayed pending the circuit's resolution.",
            65: "MEMORANDUM OPINION AND ORDER denying Defendant's motion to postpone the certified list of the Administrative Record (ECF 51) and granting Plaintiff's extension motion (ECF 56). Holds that a Rule 12(c) motion relying on Department documents does engage the record, that it is Defendant's obligation to identify the records he relied on rather than Plaintiff's to comb the FBI Vault, and that without the record the Court cannot evaluate the arbitrary-and-capricious claims. Orders a certified list by November 17, the Administrative Record produced to Plaintiff by December 1, and Plaintiff's response to the Rule 12(c) motion by December 31.",
            66: "ORDER on the foreign-language documents. Declines, on Defendant's representation, to set a deadline for completing the review, which Plaintiff had asked to be November 27. Orders a status report on December 10 stating where the review stands and when publication would begin, supported by a written declaration from a person with personal knowledge.",
            53: "MOTION TO ALTER JUDGMENT — DENIED by minute order on November 9, 2026 as 'patently insubstantial and frivolous'.",
            67: "DEFENDANT'S NOTICE OF APPEAL (Nov 17) from the November 9 order at ECF 64. Docketed as D.C. Circuit No. 26-5389 on Nov 19; a separate appeal from the consolidated 26-5299 and 26-5334.",
            68: "DEFENDANT'S CERTIFIED LIST of the contents of the Administrative Record (Nov 17), with the certification and the list as attachments, per ECF 65. Records that the required meet-and-confer was completed November 16. The record itself is due to Plaintiff by December 1.",
            69: "Transmission of the Notice of Appeal, the order appealed and the docket sheet to the D.C. Circuit (Nov 18).",
            70: "NOTICE OF APPEAL (Dec 1) by the NON-PARTY M. Eugene Gibbs-Squires, from the September 16 minute order on his motion for leave to file, the November 9 minute order on his motion to alter judgment, and the November 10 minute order on his request for leave to file review. No fee paid. The same non-party whose leave requests appear at ECF 60 and 61.",
            71: "Transmission of the notice of appeal, the order appealed and the docket sheet to the D.C. Circuit; the fee remains unpaid, and a second notice will issue when it is paid or the in forma pauperis motion is decided.",
            72: "REQUEST FOR LEAVE TO FILE REVIEW (Dec 3) — a filing styled 'NON-PARTY, JANE DOE'S NOTICE to the Court', unsigned, by a filer who is not a party. DENIED by minute order December 4: 'Leave to file is denied. Filer is not a party to the case. Filer did not sign the document.'",
            73: "DEFENDANT'S STATUS REPORT on the foreign-language review (Dec 10), 2 pages, with the declaration of DOJ Chief Information Officer Shantrell Nicole Collier at 73-1. Says the Department 'does not yet have an anticipated timing for commencing publication of the documents,' reports progress, cites the Circuit's Oct 28 denial of a stay, and asks for 30 more days with the next report due Jan 11, 2027. The declaration gives the counts: 12,382 documents imported, 8,880 attachment groups and 9,075 records tagged foreign language, 7,296 records viewed, 5,724 marked responsive; machine translation used for responsiveness, with language-proficient reviewers now being identified for redactions.",
            74: "MOTION FOR LEAVE TO APPEAL IN FORMA PAUPERIS by the NON-PARTY M. Eugene Gibbs-Squires (docketed Dec 11), 3 pages. Image-only scan with no text layer, so the registry has not read the body; the docket title and filer are all that is known. His appeal is D.C. Circuit No. 26-5418.",
            75: "MOTION FOR LEAVE TO APPEAL IN FORMA PAUPERIS by the NON-PARTY M. Eugene Gibbs-Squires, docketed Dec 17 with the document's own stamp reading Dec 14, 3 pages. Image-only, as ECF 74 was. The docket title and filer are the source of its nature.",
            76: "ORDER OF THE D.C. CIRCUIT in No. 26-5418 (Dec 23), 1 page, with the IFP application attached. Holds Gibbs-Squires's appeal at ECF 70 in abeyance pending further order and asks the district court to notify the circuit when it rules on the fee motion. The PDF's text layer extracts with a broken character map, so the registry read the docket entry and the readable portions of the document, not a clean text extraction.",
        },
        "calendar": [
            ("2026-09-24", "Answer to the Complaint due (ECF 42) — FILED as ECF 50. Also due at 11:00 am: in camera documentation that the EFTA01187999 / EFTA02504630 / EFTA01022356 redactions are victims' names, and the underlying FBI interview notes (redacted and unredacted) for four FD-302 reports (ECF 43). The notice that foreign-language review is underway is TEMPORARILY STAYED (ECF 49)."),
            ("2026-10-01", "Defendant's certified list of the contents of the Administrative Record due (ECF 42, LCivR 7(n)(1)). NOT FILED — Defendant moved to postpone it (ECF 51)."),
            ("2026-10-05", "DISCHARGED — Defendant's Notice of Compliance with the Court's Memorandum Opinion and Order, ECF 43, filed as ECF 54 at the 12:00 pm deadline (Oct. 2 minute order)."),
            ("2026-10-08", "DISCHARGED — Plaintiff's response to the motion to postpone the Administrative Record (ECF 51) filed as ECF 55, with her unopposed extension motion at ECF 56."),
            ("2026-10-13", "DISCHARGED — Defendant's reply in support of ECF 51 filed as ECF 58."),
            ("2026-10-15", "PASSED with the record unproduced — no entry records production of the Administrative Record, and the motion that would excuse it (ECF 51) is still undecided. Also the default date for Plaintiff's response to the Rule 12(c) motion under LCvR 7(b), which ECF 56 asks the Court to move; no ruling appears on that either."),
            ("2026-10-16", "DISCHARGED — Defendant's Notice of Compliance filed as ECF 59; the redacted notes were hand-delivered to chambers at 10:55 a.m., ahead of the noon deadline."),
            ("2026-11-17", "Defendant's certified list of the contents of the Administrative Record due (ECF 65). The same order requires the record itself produced to Plaintiff by December 1 and her response to the Rule 12(c) motion by December 31."),
            ("2026-11-23", "PASSED with no notice of compliance on the district docket — the fourteen days from the November 9 order ran out, and no entry records publication of the notes. The order is stayed only if Defendant moved for a stay and expedited review in the D.C. Circuit before this date; whether it did in No. 26-5389 is not visible on this docket."),
            ("2026-12-01", "The Administrative Record produced to Plaintiff (ECF 65)."),
            ("2026-12-10", "Defendant's status report on the foreign-language review, with a written declaration from a person with personal knowledge (ECF 66). No completion deadline was ordered."),
            ("2026-12-31", "Plaintiff's response to the Rule 12(c) motion for judgment on the pleadings (ECF 65)."),
        ],
    },
    "msw": {
        # Philip asked on 2026-10-24 to follow "Alison Gill's suite against the
        # FBI". The caption is her company against the Department of Justice;
        # the FBI is the component the request and the search belong to. Read
        # against the RECAP copies at ECF 15, 18, 19 and 21, not against press
        # coverage, which describes a different procedural posture.
        #
        # Two dates in this case cannot be read off the feed. CourtListener
        # truncates a docket entry's short description at 500 characters, and
        # the August 24 and September 4 scheduling orders were both served as
        # minute entries whose text is cut off mid-order. The dates below are
        # the ones ECF 19 quotes from the August 24 order, with the one-week
        # extension ECF 19 asked for noted where it applies. Do not present an
        # inferred date as an order of the court.
        "case": "MSW MEDIA, INC. v. DEPARTMENT OF JUSTICE, 1:25-cv-02518",
        "docket_id": "70999320",
        "slug": "msw-media-inc-v-department-of-justice",
        "label": "Epstein files (MSW Media v. DOJ)",
        "known": {
            1: "Complaint (Aug 2, 2025) — FOIA suit on two requests: a July 17, 2025 request to DOJ's Office of Information Policy for all grand jury testimony in the Epstein and Maxwell criminal cases, and a July 22, 2025 request to the FBI for every video created or used to train personnel how to review Epstein records, on unclassified SharePoint or on classified SharePoint or BuTube (ECF 19 ¶ 1).",
            7: "Amended complaint (Sept 4, 2025) — withdraws the OIP grand jury request and maintains and expands the claims against the FBI, as the Second through Fifth Causes of Action (ECF 19 ¶ 2).",
            8: "Plaintiff's unopposed motion for expedited consideration and a joint proposed briefing schedule, granted by the Sept 16, 2025 minute order, which set plaintiff's summary judgment motion for Sept 17, 2025 and extended the answer to 14 days after that motion is decided.",
            9: "Plaintiff's motion for partial summary judgment — the expedited-processing motion. Denied at ECF 15.",
            10: "Notice of appearance — Jason Altabet for the Department of Justice.",
            11: "Memorandum in opposition to ECF 9, with an exhibit, a statement of facts and a proposed order (Dec 9, 2025).",
            12: "Plaintiff's reply in support of ECF 9 (filed Dec 30, 2025, entered Dec 31).",
            13: "Notice of appearance — James D. Todd, Jr. for all defendants.",
            14: "Notice of withdrawal of appearance — Jason Altabet terminated.",
            15: "MEMORANDUM AND ORDER (Judge Howell, July 1, 2026) DENYING plaintiff's motion for partial summary judgment on expedited processing, and directing defendant to answer the amended complaint and the parties to file a joint status report. The expedited-processing ruling, not a merits ruling: whether the nine videos are properly withheld is still open.",
            16: "Unopposed motion to extend the answer and joint status report nunc pro tunc (Aug 6, 2026). The answer had been due July 15 and the status report July 29, and an Aug 4 order had directed plaintiff to show cause why the case should not be dismissed; the Aug 6 minute order vacated that show-cause order and granted this motion.",
            17: "ANSWER to the amended complaint (Aug 7, 2026), filed on the deadline the Aug 6 minute order set.",
            18: "JOINT STATUS REPORT (Aug 21, 2026) — each side's position on the scope of the request and on a briefing schedule for cross motions for summary judgment. This is the filing the Aug 24 scheduling order was issued upon.",
            19: "DEFENDANT'S CONSENT MOTION TO EXTEND BRIEFING DEADLINES by one week (Sept 3, 2026), so counsel could prepare the summary judgment motion around previously scheduled annual leave. Quotes the Aug 24 schedule: defendant's motion due Sept 25, plaintiff's combined opposition and cross-motion Oct 26, defendant's combined reply and opposition Nov 9, plaintiff's reply Nov 16. Granted by the Sept 4 minute order.",
            20: "Notice of appearance — Isaac C. Belfer for the Department of Justice.",
            21: "DEFENDANT'S MOTION FOR SUMMARY JUDGMENT (Oct 2, 2026) — with a memorandum, a statement of material facts, a proposed order, the Declaration of Shannon R. Hammer and Hammer declaration exhibits A through G, and four further exhibits. Asks the court to uphold the search and the categorical withholding of the responsive training videos.",
            22: "Notice of appearance — Steven Chasin for the Department of Justice.",
            23: "PLAINTIFF'S CONSENT MOTION FOR A FOUR-DAY EXTENSION of its opposition to the summary judgment motion, to 6 November 2026, on the ground that counsel has three deadlines and an in-person status conference the Monday the brief is due. Proposes a modified schedule: Plaintiff's opposition and cross-motion Nov 6; Defendant's reply and opposition to the cross-motion Nov 24; Plaintiff's reply Dec 10. First extension request, consented to, with a proposed order. GRANTED by the Nov. 2, 2026 minute order, which issued an amended scheduling order; the Nov. 3 set/reset entry carries no dates in the feed.",
            24: "PLAINTIFF'S MEMORANDUM IN OPPOSITION TO THE SUMMARY JUDGMENT MOTION AND IN SUPPORT OF ITS CROSS-MOTION — 18 pages. Argues the FBI never searched ('By FBI's own admission, it never conducted a search for records responsive to this request'), that the Epstein Files Transparency Act's list of permitted withholdings displaces FOIA's exemptions, and that if it does not, the Government has not shown it released every segregable part. Concedes redaction of names, contact information and investigative documents shown in the videos; contests obscured faces and altered voices unless the Court rules for the FBI on the statutory question; and presses the fee waiver. Raises videos created after the July 29, 2025 search, including a 'Final Training Video' processed in the Leopold case.",
            25: "CROSS MOTION FOR SUMMARY JUDGMENT — with the Leopold excerpts as Exhibit A and a proposed order. Asks the Court to deny the Government's motion, order production of the nine training videos subject to the agreed redactions, and grant the fee waiver.",
            26: "PLAINTIFF'S NUNC PRO TUNC MOTION for a six-hour enlargement, to 6:00 a.m. on November 7, of the deadline for its opposition to the summary judgment motion. Says counsel was juggling previously assigned deadlines, that final discussions with the client removed several items from controversy, and that this is the second extension request; filed as opposed because Defendant's counsel had not responded to the request. The opposition and cross-motion were filed at the extended hour.",
            27: "NOTICE OF NON-OPPOSITION to ECF 26, filed by the Department of Justice the next day. The minute order of November 10 granted the motion nunc pro tunc.",
            28: "DEFENDANT'S COMBINED MOTION TO STAY REMAINING SUMMARY JUDGMENT BRIEFING, and consent motion for an extension (Nov 23). Says the FBI, after withholding all nine videos in full, 'has determined that it will process the requested videos and aim to produce the segregable, nonexempt portions of the videos (i.e., in redacted form) by early February 2027', prioritizing Training Video 7 and adding closed captioning, while maintaining that segregation would yield 'disjointed words, phrases, sentences, or visual images' with 'minimal to no informational content' (quoting ECF 21-1 at 31-32). Plaintiff objects only to the absence of monthly interim releases.",
            29: "DEFENDANT'S CONSENT MOTION to extend its November 24 consolidated opposition and reply pending the stay decision, and, if the stay is denied, ten business days after that decision; plaintiff consents. Denied as moot by the November 24 minute order.",
            30: "PLAINTIFF'S PARTIAL OPPOSITION (Nov 24): 'welcomes FBI's willingness to properly comply with its statutory obligations' but objects to the refusal to make interim releases, calling the internal reviews 'being conducted voluntarily by FBI and are required by neither law nor policy'. Asks that any stay be conditioned on rolling releases at the end of each month, 'with a minimum of two videos released per month', and a detailed explanation for any month without two.",
            31: "DEFENDANT'S REPLY (Nov 24): says the FBI cannot both prioritize Training Video 7 and release two videos a month, because Video 7 'will require, among other things, significant research and effort to determine what information already has been publicly released pursuant to the Epstein Files Transparency Act.'",
        },
        "calendar": [
            ("2026-06-30", "The FBI completed its search and gave a categorical denial, withholding the responsive records in full under FOIA Exemptions 5, 6, 7(C) and 7(E) (ECF 19 ¶ 3). The merits now turn on whether those exemptions hold, which is what ECF 21 argues."),
            ("2026-07-01", "DISCHARGED — ECF 15: Howell denied the partial summary judgment motion on expedited processing, and ordered the answer and a joint status report."),
            ("2026-08-21", "DISCHARGED — the parties filed their joint status report as ECF 18."),
            ("2026-09-25", "PASSED with nothing filed — defendant's summary judgment motion was due this date under the Aug 24 scheduling order. ECF 19 moved it a week, and the motion was filed Oct 2 as ECF 21."),
            ("2026-10-26", "PASSED with nothing filed — no opposition or cross motion appears in the window. ECF 23, filed October 30, now asks for a four-day extension to November 6 with a proposed schedule running to December 10, which supersedes this date whether or not the Court grants it."),
            ("2026-11-02", "DISCHARGED — the minute order of this date GRANTED ECF 23 and issued an amended scheduling order whose text the feed truncates at the first colon. This entry used to say no order on ECF 23 appeared; one does, and the granted motion proposed November 6 for the plaintiff's opposition and cross motion."),
            ("2026-11-06", "DISCHARGED late — the opposition and cross motion were filed at 6:00 a.m. on November 7 under a six-hour nunc pro tunc extension (ECF 26), which the minute order of November 10 granted."),
            ("2026-11-09", "SUPERSEDED — the amended schedule the November 2 minute order issued replaces this date with a later one for the defendant's reply and opposition. ECF 23 proposed November 24, but the order's own dates are not in the feed, so this page does not assert them."),
            ("2026-11-16", "SUPERSEDED — the plaintiff's reply moves with the rest of the amended schedule; ECF 23 proposed December 10 for it. The November 2 minute order granted ECF 23, so the dates are ordered rather than merely proposed, but their text is truncated in the feed."),
            ("2026-11-24", "DISCHARGED — the minute order GRANTED ECF 28 and stayed the remaining summary judgment briefing, directed monthly interim productions of the segregable, nonexempt portions of the videos beginning January 15, 2027, and set a joint status report for February 26, 2027. ECF 29 denied as moot."),
            ("2027-01-15", "First monthly interim production of the responsive training videos (Nov 24 minute order)."),
            ("2027-02-26", "Joint status report on the production and any further proceedings (Nov 24 minute order)."),
        ],
    },
    "golf": {
        # Philip, 2026-10-24: "What about the golf course case?" He means the
        # East Potomac one, which is the only case here whose caption nobody
        # says out loud: the press calls it the golf course case and the
        # Lawfare liveblog filed it under that name.
        #
        # Read against the RECAP copies at ECF 8, 75, 76, 94 and 98 and the
        # minute orders, not against coverage. ECF 79 (the TRO opinion) and
        # ECF 95 (the recusal denial) have NO RECAP copy, so this registry has
        # not read either one; where the record below rests on what the court
        # said in them, it says so.
        "case": "DC PRESERVATION LEAGUE v. DEPARTMENT OF INTERIOR, 1:26-cv-00477",
        "docket_id": "72278895",
        "slug": "dc-preservation-league-v-department-of-interior",
        "label": "East Potomac golf course",
        "known": {
            1: "COMPLAINT (Feb 13, 2026) — D.C. Preservation League and two rec golfers, Dave Roberts and Alex Dickson, against Interior, Secretary Burgum, the National Park Service and Jessica Bowron (styled 'Comptroller Exercising the Delegated Authority of the Director' of NPS). Challenges the East Potomac redevelopment under NEPA, the National Historic Preservation Act and the NPS Organic Act, through the APA. Judge Ana C. Reyes.",
            8: "PLAINTIFFS' MOTION FOR A STAY UNDER 5 U.S.C. § 705 OR, IN THE ALTERNATIVE, A PRELIMINARY INJUNCTION (Feb 23, 2026) — alleges 30,000 cubic yards of fill and debris had been dumped on the course, containing solid waste and 'presumably contaminated with asbestos', some of it from the White House East Wing demolition. Seeks to halt work and to have the material removed.",
            34: "MOTION TO DISMISS for lack of jurisdiction and for failure to state a claim (Apr 10, 2026). The jurisdictional theory is the one the case turns on: no final agency action, so nothing for the court to review.",
            51: "Plaintiffs' motion for expedited discovery (May 14, 2026) — the vehicle by which the plaintiffs tried to get behind the government's assurances before relief was decided.",
            72: "MOTION FOR LEAVE TO FILE AN AMENDED COMPLAINT (Sept 18, 2026, Rule 15). Briefed at ECF 78 (defendants' opposition) and ECF 81 (plaintiffs' reply), and still undecided as of Oct 23.",
            74: "NOTICE OF ACTIVITY (Oct 9, 2026) — the Friday-evening notice that NPS would begin removing up to 529 trees the next morning, attached to the declaration of Kevin Griess, Superintendent of National Mall and Memorial Parks. The three days' notice the Court had been promised, compressed into twelve hours before a holiday weekend.",
            75: "DEFENDANTS' MOTION FOR SUMMARY JUDGMENT and response in opposition to plaintiffs' Rule 15 motion (Oct 9, 2026). Its proposed order (75-2) shows the shape of the case: counts 1-6 challenge the course rehabilitation, counts 7-11 challenge the decision to temporarily stockpile soil at the park, and it asks for judgment on standing, final agency action, ripeness or the merits.",
            76: "PLAINTIFFS' EMERGENCY MOTION FOR A TEMPORARY RESTRAINING ORDER or, alternatively, a 14-day stay under 5 U.S.C. § 705 (Oct 11, 2026) — filed after 529 trees came down in one day. Argues NEPA segmentation: the government breaking one project into pieces and calling each piece independent, citing Delaware Riverkeeper Network v. FERC, 753 F.3d 1304 (D.C. Cir. 2014). Also asks for three business days' written notice before any irreparable modification to the park.",
            78: "Defendants' memorandum in opposition to the Rule 15 motion, filed Oct 9, 2026.",
            79: "MEMORANDUM OPINION (Oct 13, 2026) granting the emergency TRO. No RECAP copy in the feed, so this registry has not read it; the docket says only that it granted ECF 76. The TRO barred further tree removal and required notice, and it ran to Oct 26 — that end date comes from the October reporting, not from a document this registry has read.",
            80: "MOTION FOR PRELIMINARY INJUNCTION (Oct 14, 2026), which is the motion that survived the TRO. Briefed at ECF 84 (opposition, Oct 16) and ECF 88 (reply, Oct 17); heard and TAKEN UNDER ADVISEMENT at the Oct 19 evidentiary hearing.",
            81: "Plaintiffs' reply in support of the Rule 15 motion, filed Oct 14, 2026.",
            83: "MOTION for leave to file an amicus brief by Hains Point Runners and Cherry Blossom, Inc. (Oct 15, 2026), granted at ECF 97.",
            84: "Defendants' memorandum in opposition to the preliminary injunction motion (Oct 16, 2026).",
            86: "DEFENDANTS' MOTION TO DISQUALIFY JUDGE AND RELEASE AUDIO (Oct 16, 2026) — the Associate Attorney General's office, having added four lawyers in two days, asked Reyes to recuse on grounds of bias. Denied at ECF 95.",
            88: "Plaintiffs' reply in support of the preliminary injunction motion (Oct 17, 2026).",
            90: "Plaintiffs' response to the motion to disqualify (Oct 18, 2026).",
            91: "NOTICE OF FACTUAL DEVELOPMENT REGARDING RELEASE OF GOLF COURSE DESIGN (Oct 18, 2026) — the President's two Truth Social posts announcing a Tom Fazio championship design and a Nov 15 closure for about 15 months. Filed by the plaintiffs and taken judicial notice of by the Court the same day.",
            94: "DEFENDANTS' RESPONSE TO THE COURT'S ORDER ON FINAL AGENCY ACTION (Oct 18, 2026), signed by Associate Attorney General Woodward. Maintains there is no final agency action: the plan is not final, and redesigning a golf course is not 'rule, order, license, sanction, [or] relief' under 5 U.S.C. § 551(13). Says a decision to redesign the art exhibits in a Smithsonian museum would not be agency action either, and that the Court's order mischaracterized the government's position.",
            95: "MEMORANDUM OPINION AND ORDER (Oct 18, 2026) DENYING the motion to disqualify. No RECAP copy in the feed, so this registry has not read it; the docket records that the main document was replaced on Oct 19.",
            96: "NOTICE OF FACTUAL DEVELOPMENT REGARDING ANOTHER SOCIAL MEDIA POST BY THE PRESIDENT (Oct 19, 2026) — filed the morning of the hearing, after the President posted that work would begin 'IMMEDIATELY'.",
            97: "AMICUS BRIEF of Hains Point Runners and Cherry Blossom, Inc. (entered Oct 15, 2026).",
            98: "AMENDED AND SUPPLEMENTAL COMPLAINT (filed Oct 15, entered Oct 21, 2026) — eleven counts, the first six on the rehabilitation and counts 7-11 on the soil stockpiling. Filed without leave having been granted and while ECF 72 was still pending, so the docket holds both the motion and the pleading.",
            99: "PLAINTIFFS' MOTION TO EXTEND THE TRO AND RESUME THE TESTIMONY OF GREGORY WISCHER, or alternatively to order production of text messages (Oct 22, 2026). DENIED the same day by minute order, without prejudice to renewing the testimony request before a permanent injunction hearing — but the Court ordered the Government to ensure Wischer preserved his personal phone and expanded the preservation order to any material on the East Potomac course and this litigation. That preservation order is the part that outlived the motion.",
            100: "MOTION for leave to file an amicus brief by the Washington Area Bicyclist Association (Oct 23, 2026). The most recent entry.",
            101: "ORDER GRANTING the preliminary injunction (Oct 26, 2026) — bars cutting, felling, removing, girdling, topping or substantially pruning any tree in East Potomac Park absent Court order, with an imminent-safety exception requiring notice within 24 hours and a sworn declaration from a senior NPS employee; requires ten business days' written notice before any course closure or irreversible modification, listing seven particulars including who authorized the action and whether it relates to the Washington National Plan or a Fazio design; orders DOI to notify its employees by Oct 28 and Fazio Designs, Tom Fazio and Gavin Fazio by Oct 30; orders a show-cause response on preservation by Oct 28 at 10:00 a.m.; and sets a $1.00 bond by Nov 2.",
            103: "MEMORANDUM OPINION (Oct 26, 2026), 70 pages, accompanying the injunction. Finds as fact that 'the Washington National Plan exists' — a plan to replace the course with a Fazio-designed championship course — resting on the President's repeated statements, the Secretary's silence, the soil dumping, the lease termination, the June tour and the tree removal. Finds the Tree Management Plan was 'part of the Washington National Plan' and that the CLR-compliance justification is 'pretextual'. Finds the individual plaintiffs have standing, DCPL lacks organizational standing but has associational standing through a member. Finds plaintiffs likely to succeed on the NEPA segmentation claim, rejecting the government's reliance on Seven County. Assesses Griess and Lands credible, Wischer not credible, and calls part of Bowron's declaration misleading. Notes the government's statement that it intends to remove 300 more trees if the TMP proceeds as planned. Opens by observing that DOJ urged the Court not to believe the sitting President.",
            108: "DEFENDANTS' POSITION STATEMENT ON PLAINTIFF'S MOTION FOR EXTENSION — does not oppose ECF 104's request to extend the time to oppose the summary judgment motion (Dkt. 75), pursuant to the Court's Oct 28 minute order requiring a position by 5:00 p.m.",
            111: "DEFENDANTS' NOTICE under the preliminary injunction — discloses that on Friday, October 30, NPS will submit to the NCPC a Tom Fazio rendering for a 'World Class, championship-level golf course' capable of hosting the U.S. Open, the PGA Championship, the Ryder Cup and the Presidents Cup, for consideration at the NCPC's December 3, 2026 meeting; that NPS will close East Potomac Park south of Buckeye Drive, including the Golf Course, on November 15, 2026 'consistent with the President's directive'; and that NPS entered a new lease with National Links Trust on October 28 ending its operation of East Potomac by November 15. Gives the sea wall's disrepair as an independent reason for the closure. The first document in which the government states a plan and a closure date.",
            112: "DEFENDANTS' MOTION TO STAY THE PRELIMINARY INJUNCTION PENDING APPEAL — asks the Court to stay its order by November 4, 2026. Argues plaintiffs lack standing (invoking the Supreme Court's NTHP decision on aesthetic and historic interests), that redesigning a golf course is not agency action and no final plan exists, and that the NEPA segmentation holding misreads Seven County. Says the injunction is overbroad under Monsanto because it reaches all of East Potomac Park and every tree, substitutes the Court for NPS as manager, and imposes notice requirements contrary to Vermont Yankee.",
            113: "PLAINTIFFS' NOTICE OF FACTUAL DEVELOPMENT — quotes the President's 6:08 a.m. post of October 19, 2026, announcing that work 'is scheduled to begin IMMEDIATELY!', with the post as Exhibit A. The header reads Filed 10/29/26 and the signature block reads October 19, which is the date of the post rather than of the filing. SUPERSEDED the same day by ECF 114.",
            114: "AMENDED NOTICE OF FACTUAL DEVELOPMENT — 'This Amended Notice supersedes the Notice filed earlier today as ECF 113.' Reports the President's post of 10:43 p.m. Eastern on October 28, 2026, calling the course 'highly dangerous, dilapidated, and absolutely disgusting', describing the sea wall and driving range, and saying 'We will hold the judge, Ana C. Reyes, fully responsible for anybody who is hurt, or killed' on it. Attaches the posts as Exhibit A and the October 26 post as Exhibit B. This is the filing that carries the week's newest statement; ECF 113 does not.",
            116: "PLAINTIFFS' MOTION TO COMPEL PRODUCTION OF THE OCTOBER 30 NCPC FILINGS — says Defendants declined to provide the submission Plaintiffs must respond to by November 5 under the Court's minute order, that counsel represented the material is usually public within 10 to 14 days and might be available November 3, and that counsel had no authority either to produce it sooner or to join a call with the Court. Asks for an order compelling production, or an explanation, by 10:00 a.m. October 31.",
            124: "DEFENDANTS' MOTION FOR EXTENSION OF TIME — one more week, to November 9, 2026, for the proposed preservation order, to consult records experts. Plaintiffs consent. Granted by minute order the same day.",
            125: "DEFENDANTS' NOTICE on whether a contract exists with Fazio Design, Tom Fazio or Gavin Fazio, in answer to the Oct. 30 order. After consulting the Office of the White House Counsel and 'an otherwise diligent inquiry', counsel 'reasonably believes that no contract exists between Tom Fazio, or Gavin Fazio, or Fazio Design and the United States'. Quotes the Court's Oct. 30 statement, 'I just don't find that credible', and argues that discovery is improper in an APA case, that the White House is not an agency, and that discovery into White House affairs raises separation-of-powers and executive-privilege concerns.",
            127: "PLAINTIFFS' RESPONSE on the deliberative process privilege. Quotes ECF 121 as asserting that the date is 'clearly both predecisional and deliberative' and renewing the objection to extra-record discovery. Argues the plan is final, so the date is not predecisional; that a date is an independently ascertainable historical fact the privilege does not reach; that the privilege does not shield the misconduct the Court found; and that the Court already held extra-record discovery warranted by a strong showing of bad faith and a bare record.",
            128: "PLAINTIFFS' OPPOSITION TO THE MOTION FOR STAY PENDING APPEAL — 15 pages, with the NCPC submission as Exhibit 1. Argues no strong showing on standing, final agency action or NEPA; that the Court's factual findings are reviewed for clear error; and that the NCPC submission itself acknowledges 'thin[ning] trees' and a new seawall as part of the plan to replace the course with a Fazio-designed championship layout. Reports the Oct. 31 in-person meet-and-confer and an agreement in principle on clarifying edits to the 24-hour notice rule, and says the objection to the ten-day notice was largely mooted by the November 15 announcement.",
            129: "DEFENDANTS' NOTICE OF PROPOSAL on the notice requirement, after the Oct. 31 meet-and-confer reached an impasse. Asks that no notice be required at all; in the alternative asks for a partial stay as to the area north and west of Buckeye Drive (the Long Bridge project, an AT&T antenna at NPS NAMA headquarters, the maintenance yard, the tennis center) and six specific edits to the order, including striking item (4) and the paragraph about notice if any entity or individual seeks to change the park.",
            131: "DEFENDANTS' NOTICE of a redacted version of the sealed Nov. 3 filing responding to the order for 'the names of all individuals who have participated in preparing the submission identified at Docket 111-1 to the National Capital Planning Commission'. The redacted submission is Exhibit A; the exhibit itself is not in the feed.",
            133: "PLAINTIFFS' NOTICE OF PROPOSAL — accepts five clarifications to the notice provisions ('thereafter'; 'southeast of Buckeye Drive, SW'; the item (3) wording; striking item (4); striking the seventh paragraph) and opposes Defendants' request to lift the notice requirement. Objects to describing the agreed edits as a 'stay' of any part of the injunction.",
            135: "AMICUS BRIEF of the Washington Area Bicyclist Association in support of Plaintiffs, dated Nov. 2 and entered Nov. 5. Argues the park's bicycle loop is part of the recreational resource Congress protected; that the Oct. 9 categorical exclusion 'contemplated removal of 529 trees' and the operation exceeded that count by roughly 200 smaller trees; and that NEPA, the NHPA and the Organic Act require review before the work proceeds.",
            139: "PLAINTIFFS' MOTION FOR A TEMPORARY RESTRAINING ORDER OR, ALTERNATIVELY, A 14-DAY STAY UNDER 5 U.S.C. § 705 AGAINST CLOSURE OF EAST POTOMAC PARK — three pages, with a memorandum in support, the NCPC presentation as Exhibit A and further exhibits. Says the closure will serve 'to implement the President's direction' to close the park 'in order to renovate and rebuild' the course, and claims NEPA, NHPA, APA and Organic Act violations. The Nov. 4 set/reset entry sets the Government's response for Nov. 9, the reply for Nov. 10, and a motion hearing for 10:00 a.m. on Nov. 13 in Courtroom 12.",
            140: "DEFENDANT'S REPLY on the deliberative process privilege. Argues the bad-faith finding that allowed extra-record discovery carries no automatic piercing of the privilege, which requires conduct 'severe enough to qualify as nefarious or extreme government wrongdoing'; that drafting decisions about tree removal and course type, as the Court described them, 'are not misconduct'; that the Court found final action 'at some point well before October 15, 2026', so the NCPC submission finalized Oct. 30 falls outside the record; and that Defendants are not estopped from arguing that a golf course redesign is not agency action.",
            141: "MOTION FOR LEAVE TO FILE A SUPPLEMENTAL BRIEF OF AMICI CURIAE HAINS POINT RUNNERS AND CHERRY BLOSSOM, INC. — nine recreational runners and the organization behind the Credit Union Cherry Blossom Ten Mile Run, addressing the seawall rationale, the Hains Point perimeter roadway and Ohio Drive, and the harm the closure would cause recreational users. Plaintiffs consent; Defendants take no position.",
            143: "AMENDED ORDER amending the preliminary injunction at ECF 101, incorporating the five clarifications the parties agreed to at ECF 129 and ECF 133. The 24-hour public-safety notice now plainly runs from after the threat is addressed ('with notice to the Court and Plaintiffs within 24 hours thereafter'); the geographic scope is narrowed to East Potomac Park southeast of Buckeye Drive SW; and the requirements to report any outside entity seeking to change the park, and to name everyone who will carry out an action, are struck. The tree prohibition is otherwise unchanged. The six particulars a closure or modification notice must contain remain, and item (6) still asks whether the action is taken in connection with the Washington National Plan or any Fazio design.",
            144: "MEMORANDUM OPINION AND ORDER, 16 pages, DENYING the Government's motion to stay the preliminary injunction pending appeal (ECF 112). Opens by contrasting the government's 'intrusive judicial oversight' complaint with the record: 'If—as the Government has insisted since February—park officials had planned nothing more than to manage a golf course, the Court would have stayed in the gallery. As it had for months. The record, however, shows that during those same months DOI has been planning the opposite. Not to manage, but to destroy the historic East Potomac Golf Course.' Finds the motion 'does little more than rehash legal arguments it has previously made' and answers each ground: standing, agency action ('the wholesale destruction of a historic site' falls within the term's 'broad sweep'), finality, NEPA segmentation, irreparable injury and the balance of equities. Holds the injunction reaches only tree removal, that the safety exception requires notice only after action, and that the NCPC submission of October 30 contradicts the government's earlier representations. On extra-record discovery, applies Esch and both Theodore Roosevelt factors, finds bad faith, and defends the compelled testimony of Bowron, Griess, Lands and Wischer while noting it did not compel Secretary Burgum or any presidential communication.",
            145: "DEFENDANTS' NOTICE OF PROPOSED PRESERVATION ORDER — the government's draft, filed under the November 9 deadline the Court extended at ECF 124.",
            146: "PLAINTIFFS' NOTICE OF PROPOSED PRESERVATION ORDER — the plaintiffs' competing draft.",
            147: "DEFENDANTS' COMBINED MEMORANDUM IN OPPOSITION TO THE TRO AND THE MOTION FOR A STAY PENDING APPEAL, 37 pages. Argues the requested relief exceeds what the Court may give, that plaintiffs still lack standing, that a temporary closure causes no irreparable harm, that no final agency action exists, that the NEPA segmentation claim fails under Seven County, and that the NEPA, NHPA and Organic Act claims are unripe; asks in the alternative that any relief be stayed pending appeal.",
            148: "PRESERVATION ORDER, entered November 10. Applies to the Government, meaning Defendants and the Department of Justice, and covers anything bearing on a redesign of the course; every declaration and filing in the litigation, named individually; the November 15 closure decision at ECF 111; the Tree Management Plan, its compliance exhibits, the seawall renovation, the NCPC submission and the lease with National Links Trust including the December 2025 termination; the President's Truth Social posts of June 28 and October 18, 19, 26 and 28; and communications to or from any Interior or Park Service employee, including Deputy Chief of Staff Gregory Wischer on his personal cell phone, touching the course, the litigation or the National Garden of American Heroes Foundation. Privileged material must be retained. Distribution to custodians by November 12 at noon, and a notice naming each confirmed custodian by 6:00 p.m. on November 16, which may be filed under seal.",
            149: "PLAINTIFFS' REPLY IN SUPPORT OF THE TRO OR 14-DAY STAY, 28 pages. Opens on the stay denial: 'Defendants rely, as they have for months, on the litigation equivalent of a mulligan.' Argues the closure is another step in the Washington National Plan, that the seawall rationale is new and unexplained, that the record shows extensive seawall work done elsewhere without closing a park and a Marine Corps Marathon run past the seawall three days before the closure was announced, and that the Acting Director's declaration does not say what the government's notice said it says.",
            150: "PLAINTIFFS' RESPONSE on whether the sealed filing at Dkt. 130 should be unsealed, filed at the November 12 deadline.",
            151: "DEFENDANTS' RESPONSE on the same question. Argues any NCPC submission occurred after October 15 and so cannot be part of the administrative record, and that inquiries into who prepared documents outside the record exceed the APA's waiver of sovereign immunity.",
            154: "DEFENDANTS' NOTICE attaching an UNREDACTED copy of Dkt. 130 to comply with the Court's noon order of November 12, while renewing the objection that ordering the names produced is not a legitimate exercise of Article III authority.",
            155: "DEFENDANTS' NOTICE OF RECORD OF DETERMINATION — reports that the National Park Service published, on November 12, the Record of Determination for the Temporary Closure of East Potomac Park South of Buckeye Drive, and links it.",
            152: "PLAINTIFFS' RESPONSE TO THE COURT'S NOVEMBER 7 MINUTE ORDER APPOINTING A SPECIAL MASTER. Takes no position on the process or on the appointment of Jessie K. Liu, and records what the minute order does: it gave notice of a special master appointed to investigate whether Department of Justice or Department of Interior counsel committed ethical violations in this matter through October 31, 2026, and gave the parties an opportunity to respond.",
            156: "DEFENDANTS' RESPONSE TO THE NOVEMBER 7 MINUTE ORDER — opposes any special master. Says there is 'no reasonable basis for conducting an ethics inquiry'; that Defendants and the Department of Justice do not consent to the appointment of 'Ms. Jessie Liu or any Special Master'; and that Rule 53(a) permits appointment over objection only on an exceptional condition or where a judge or magistrate cannot timely handle the matter, neither of which it says applies. Notes the Court said at the October 30 hearing that it is 'fully prepared to conduct this inquiry itself'.",
            157: "MOTION for leave to appear pro hac vice for Monisha Cherayil, for the plaintiffs. Granted by minute order the same day.",
            153: "MOTION for leave to appear pro hac vice for Monisha Cherayil, denied by minute order the same day because Question 7 of the declaration was left unanswered; counsel may correct and refile.",
            159: "TEMPORARY RESTRAINING ORDER (Nov 14, 2026), 30 pages, granting ECF 139. Bars closing East Potomac Park and the East Potomac Golf Course during the hours they were open on November 14, and bars using the absence of golf operations as a reason to exclude the public, while not requiring the government to operate the course or contract a concessioner. Keeps the rest of the park south of Buckeye Drive, including Ohio Drive, open except in the immediate vicinity of active seawall repair and for articulated imminent safety threats, which require notice within 24 hours and a sworn NPS declaration. Distribution by noon Nov 15; $1.00 bond by Nov 20; in force through November 28, 2026. Finds the operator and seawall rationales pretextual and the government likely in violation of NEPA and the APA for closing a national park without notice and comment. Opens: 'The Department of the Interior has progressed from removing the trees to removing the people from East Potomac Park.' No RECAP copy in the feed; read from the Justia copy (Document 159, Filed 11/14/26).",
            163: "JOINT STATUS REPORT (Nov 17) on the briefing schedule for the plaintiffs' forthcoming PI motion, filed under the Nov 16 minute order. No agreement. Plaintiffs: PI motion Nov 25; opposition Dec 2; reply Dec 7; hearing Dec 8 with testimony from Bowron and Griess; extend the TRO to Dec 12 because the 14-day period straddles Thanksgiving. Defendants: PI motion Nov 19; combined opposition and stay motion Nov 23; combined reply and opposition Nov 25; waive hearing; rule before the TRO expires Nov 28. Says the Court 'has everything it needs' and that extra witness testimony, 'even with a prior finding of bad faith (which Defendants continue to dispute), would be without basis.'",
            165: "DEFENDANTS' NOTICE under the TRO's safety exception (Nov 17): a section of Ohio Drive around an open manhole for about four hours on Nov 16; the Field House restricted from Nov 16 while National Links Trust removes its property; the driving range's upper floor restricted about 24 hours from Nov 16 and reopened Nov 17. Supported by the Griess declaration. Says the areas otherwise remain open and that no trees or irreversible modifications are involved.",
            166: "PLAINTIFFS' SECOND MOTION FOR EXPEDITED DISCOVERY (Nov 18), 3 pages plus a memorandum and exhibits. Seeks leave to subpoena National Links Trust for documents and deposition testimony. Says NLT held a 50-year lease from 2020 to 2025 and stayed as operator in holdover until Nov 15, and that the government ousted NLT 'as a step in implementing the Washington National Plan and to engineer grounds to close the golf course and East Potomac Park by leaving East Potomac Golf Course without an operator.' Invokes the APA bad-faith exception and the Guttenberg factors.",
            167: "TRANSCRIPT of the November 13, 2026 motion hearing before Judge Reyes, pages 1-141, court reporter William Zaremba. No RECAP copy; the feed links only to the PACER document page. The TRO opinion at ECF 159 quotes the rough transcript of this hearing throughout.",
            168: "DEFENDANTS' NOTICE OF INTERLOCUTORY APPEAL to the D.C. Circuit from ECF 159, filed Nov 18. Docketed as No. 26-5390 on Nov 19.",
            171: "JOINT STATUS REPORT (Nov 19) on special-master briefing, per the Nov 18 minute order. Defendants propose a brief by Dec 10 arguing that 'an ethics investigation, including one conducted by a Special Master, is not necessary in this case'; plaintiffs reserve a response within 14 days. Defendants do not concede that plaintiffs' participation is necessary.",
            172: "PLAINTIFFS' SECOND MOTION FOR EXTENSION OF TIME (Nov 19), 21 days to Dec 21, to respond to the summary judgment motion at ECF 75; defendants consent. Says the parties are in a 'fourth round of preliminary relief-briefing' and that 'two appeals are now pending' at the circuit. Granted by minute order Nov 20.",
            173: "DEFENDANTS' MEMORANDUM IN OPPOSITION to ECF 166, 13 pages. Says discovery is 'the exception, not the rule' in APA cases; the record is adequate for the PI question; the bad-faith finding (Oct 19 Tr. 10:24-12:9) does not open discovery into the separate NLT lease decision; plaintiffs brought no claim challenging the lease; and the requests are overbroad. Says Defendants consented to converting the TRO motion into a PI motion. Closes with Thomas's partial concurrence in Department of Commerce v. New York: 'It is not difficult for political opponents of executive actions to generate controversy with accusations of pretext, deceit, and illicit motives.'",
            174: "DEFENDANTS' NOTICE under the TRO (Nov 20) of road-race closures on Ohio Drive, 5:00-9:30 a.m. on Nov 21, Nov 29, Dec 6 and Dec 19, with the Griess declaration. Describes them as routine and consistent with historical practice.",
            175: "DEFENDANTS' NOTICE (Nov 25) of an anticipated temporary partial closure of Ohio Drive south of Buckeye Drive, beginning Thursday November 26 and ending once flooding subsides, currently anticipated Saturday November 28, under the TRO's safety exception and with the declaration of Michael Commisso, Deputy Superintendent of National Mall and Memorial Parks. Says the closure does not otherwise restrict the park or the course and is not in connection with the redesign plan.",
            176: "PLAINTIFFS' MOTION FOR A PRELIMINARY INJUNCTION or, alternatively, a stay under 5 U.S.C. § 705, against closure of East Potomac Park (Dec 1), with a memorandum and exhibits. Asks the Court to require continued operation and maintenance of the course for organized public golf; says Defendants concede the closure will serve 'to implement [the President's] direction' and rely on rationales the Court has already found pretextual.",
            177: "NOTICE OF APPEARANCE by Caroline S. Van Zile for the District of Columbia (Dec 2).",
            178: "The District of Columbia's MOTION FOR LEAVE TO FILE AN AMICUS BRIEF in support of the plaintiffs' preliminary injunction motion (Dec 2), with the brief attached.",
            179: "AMICUS BRIEF of the District of Columbia (Dec 3), 12 pages, in support of the preliminary injunction. Argues the closure would sharply reduce affordable public golf, noting the course hosted 124,500 rounds in 2025, and would remove non-golf recreation along Hains Point Loop; invokes Congress's 1897 mandate to preserve the park 'for the recreation and pleasure of the people'.",
            180: "ORDER (Dec 4) — the Court intends to take judicial notice of eighteen Truth Social posts by President Trump (seven on Nov 28, and posts of Nov 24, Nov 15, four on Nov 14, four on Oct 20 and one on Oct 19), under FRE 201; objections may be presented orally at the December 8 hearing.",
            181: "DEFENDANTS' COMBINED MEMORANDUM IN OPPOSITION TO THE PI MOTION AND MOTION FOR STAY PENDING APPEAL (Dec 6), 55 pages. Three grounds: the complaint was never amended to challenge the Nov 12 closure Record of Determination, so the Court lacks jurisdiction; BAAJA (Pub. L. No. 119-155, H.R. 2347, signed Dec 3, 2026) 'significantly curtails the authority of federal courts to enter injunctive relief based on' the NEPA and NHPA claims; and the traditional PI factors fail. Asks in the alternative that any injunction be stayed pending appeal. Records that the ROD published at 91 Fed. Reg. 73616-19 (Nov 16).",
            182: "PLAINTIFFS' REPLY IN SUPPORT OF THE PI MOTION (Dec 7), 34 pages. Says BAAJA is no barrier: it does not touch the Organic Act claim, and its NEPA limitation applies by its terms to claims filed on or after enactment. Drops the NHPA claim as a basis for this motion (n.2). Argues the claim is within the complaint, standing, final agency action, arbitrary-and-capricious closure, NEPA and the Organic Act, and that the stay request is premature.",
            183: "DEFENDANTS' NOTICE (Dec 8) attaching the December 4, 2026 submission to the National Capital Planning Commission, per counsel's statements at the Dec 8 hearing.",
            184: "PLAINTIFFS' COMBINED SUPPLEMENTAL BRIEF AND CONDITIONAL MOTION FOR LEAVE TO FILE A SUPPLEMENTAL COMPLAINT (Dec 9), 11 pages. Argues the 36 C.F.R. § 1.5 notice-and-comment failure is an Accardi claim cognizable under 5 U.S.C. § 706(2)(A) and already within the operative complaint at ECF 98 ¶ 154; moves in the alternative under Rule 15(d) to supplement, saying supplementation would not moot the PI motion or the prior injunction.",
            185: "PLAINTIFFS' CONDITIONAL MOTION FOR LEAVE TO SUPPLEMENT THE OPERATIVE COMPLAINT (Dec 9), with the proposed supplement attached. The same filing entered a second time as ECF 184.",
            186: "DEFENDANTS' MEMORANDUM IN RESPONSE TO THE DECEMBER 9 MINUTE ORDER (Dec 11), 13 pages, with the Flis declaration at 186-1. Says a failure-to-conduct-rulemaking claim 'must be brought under' § 706(2)(D); that the operative complaint does not encompass a challenge to the Nov 12 closure Determination; that later agency action cannot bolster an earlier finality finding; that NCPC may accept tentative materials but 'cannot issue a final approval ... without completion of the required NEPA and NHPA process'; and that Rule 15(d) does not authorize conditional motions.",
            187: "PLAINTIFFS' RESPONSE TO DEFENDANTS' SUPPLEMENTAL BRIEF AND REPLY IN SUPPORT OF THE CONDITIONAL MOTION (Dec 11), 10 pages. Says no authority makes § 706(2)(D) exclusive and a notice-and-comment violation 'standing alone' establishes arbitrary and capricious action; the complaint's course-of-conduct allegations already support finality; and the NCPC regulations required the environmental documentation at the Dec 4 submission, where 'the fact that [a] practice is longstanding cannot render it lawful.'",
            188: "MEMORANDUM OPINION (Dec 12), 68 pages, granting the preliminary injunction. Holds, in what it calls the first judicial decision interpreting BAAJA, that the Act's limits on injunctive relief do not reach plaintiffs' NEPA claim, because BAAJA defines 'claim' as one filed on or after enactment and § 111(c)(5)(B) sits under the header 'Procedural Matters for Claims'; and that even if it applied, the plaintiffs' separate APA § 706(2)(A) claim is 'a Federal law other than' NEPA. Finds a substantial likelihood of success on the NEPA segmentation claim and on the APA claim that the closure's stated reasons — seawall, safety, and no operator — do not explain an indefinite closure. Does not reach the § 1.5(b) rulemaking theory, holding it is not in the operative complaint.",
            189: "ORDER (Dec 12) granting the preliminary injunction. Requires the course open and accessible on its historic seasonal schedule, maintained to historic seasonal standards, and operational for play by January 15, 2027; the park south of Buckeye Drive SW (including Ohio Drive SW) open except near active seawall repair and imminent safety threats; a 24-hour written notice with a sworn senior NPS declaration for emergency closures; a joint status report by December 23, 2026 comparing historic schedules and naming the operator; and a $1.00 bond by December 18. The court made itself available Sunday, December 13 for emergency clarification.",
            190: "DEFENDANTS' NOTICE OF INTERLOCUTORY APPEAL (Dec 13) from the Dec 12 opinion and order (ECF 188, 189). Docketed as D.C. Circuit No. 26-5430.",
            192: "Transmission of the notice of appeal, the order appealed and the docket sheet to the D.C. Circuit (Dec 14); the docketing fee was not paid because the appeal was filed by the United States.",
            193: "DEFENDANTS' RESPONSE TO THE COURT'S NOVEMBER 20, 2026 MINUTE ORDER (Dec 15), 24 pages. Rejects 'any suggestion' of an ethical violation and asks the court to reconsider and forgo its announced plan to initiate an ethics inquiry, addressing the five lines of inquiry identified at the October 30 hearing.",
            194: "DEFENDANTS' MOTION FOR STAY PENDING APPEAL (Dec 16), 12 pages, asking the court to rule by Monday, December 21. Reasserts the standing, finality and ripeness objections; argues BAAJA's remedy limits apply because § 111(c)(5)(B) turns on 'authorizations' rather than 'claims', citing Salazar v. Paramount Global (Dec 9, 2026); and says the injunction forces unrecoverable spending and intrudes on the Executive Branch's internal operations.",
            195: "PLAINTIFFS' STATUS REPORT (Dec 17) responding to the December 9 minute order and defendants' response at ECF 193, 2 pages. The copy in the feed has no readable text layer, so the registry has not read the body; the docket title and filer are all that is known.",
            196: "PLAINTIFFS' MOTION FOR EXTENSIONS OF TIME (Dec 17), 3 pages: a 14-day extension to January 4, 2027 to file a Rule 56(d) motion in response to the summary judgment motion at ECF 75, and an opposition 30 days after denial of that motion or completion of Rule 56(d) discovery. The third extension request. Granted in part by the December 18 minute order, which sets the Rule 56(d) motion for January 15, 2027.",
            197: "JOINT STATUS REPORT (Dec 23), 5 pages, per the December 12 order. Answers all three questions: the government is 'continuing to evaluate options for contracting with an acceptable third party to operate the East Potomac Golf Course' under the FAR, and will operate the course itself if no operator is secured by January 15, 2027; lists the functions it will perform (staff the White, Red and Blue courses, miniature golf and the driving range; install tee markers, cups and pins; recreation.gov reservations; turf maintenance); and states the historic schedule of seven days a week, 6:00 a.m. to 7:00 p.m. or daylight, which it will run from January 15. Plaintiffs call the plan a reasonable start, say compliance 'remains to be seen,' and see no need for further intervention now; they ask for another report on January 15, which Defendants call 'not warranted,' offering a Notice of Compliance instead. The $1.00 bond was deposited the day before, four days after the December 18 date.",
        },
        "calendar": [
            ("2026-10-26", "DISCHARGED — the temporary restraining order ran out and the Court granted the preliminary injunction the same day, as ECF 101, with the memorandum opinion at ECF 103 (see the known map)."),
            ("2026-11-02", "Four things due under the Oct 26 order and the Oct 30 minute order: Plaintiffs' $1.00 bond (ECF 101); the parties' proposed preservation order (Oct 30 minute order); the Government's list of everyone who worked on the NCPC submission and its brief on whether deliberative process privilege protects the date tree removal or a links-style design entered that submission (which it may file under seal); and its disclosure of whether any contract exists with Fazio Design, Tom Fazio or Gavin Fazio."),
            ("2026-11-03", "The parties must file a joint proposal revising the Court's notice requirement by 10:00 a.m., or, failing agreement, the Government files its own at 10:00 a.m. and Plaintiffs file theirs November 4. Also due: Plaintiffs' response on the deliberative-process question."),
            ("2026-11-04", "Defendants ask the Court to rule on their motion to stay the preliminary injunction pending appeal by this date (ECF 112). A request, not an order."),
            ("2026-11-05", "Plaintiffs must file any motion in connection with the NCPC submission (Oct 30 minute order), which is also the date ECF 116 says they must respond to it. The Government's reply is due November 6."),
            ("2026-11-15", "The date the President's Oct 18 Truth Social post gives for closing the course to play, for a renovation it says will last about 15 months. Recorded in the docket at ECF 91 and 96 and judicially noticed by the Court; it is a statement by the defendant's principal, not an order, and the government told the Court there was no plan to close the course. ECF 111, filed October 28, confirms the closure and adds that NPS closes the park south of Buckeye Drive that day. The Record of Determination NPS published on November 12 and noticed at ECF 155 makes the closure effective this day, with public access restrictions at 9:00 p.m. The temporary restraining order at ECF 159, entered November 14, barred the closure, and the park remained open."),
            ("2026-11-16", "By 6:00 p.m. the Government must file a notice identifying, by name and title, each confirmed custodian to whom the November 10 preservation order was distributed, with the date each received it, and each custodian who received any earlier litigation hold (ECF 148). It may file the notice under seal. No notice appears in the feed."),
            ("2026-11-23", "SUPERSEDED — the Court set its own schedule by minute order this day rather than adopting either party's proposal; the preliminary injunction motion is due December 1 and the hearing is December 8."),
            ("2026-11-25", "SUPERSEDED — no preliminary injunction motion was filed on this date; the Court's November 23 order sets it for December 1."),
            ("2026-11-28", "DISCHARGED — the Court extended the temporary restraining order through December 12 by minute order of November 23."),
            ("2026-12-01", "Plaintiffs' motion for a preliminary injunction due at 5:00 p.m. (Nov 23 minute order)."),
            ("2026-12-03", "The National Capital Planning Commission's meeting at which the Fazio rendering submitted October 30 will be considered (ECF 111)."),
            ("2026-12-04", "The parties' jointly prepared key cases binders, limited to cases not in earlier binders, due to chambers at 2:00 p.m. (Nov 23 minute order)."),
            ("2026-12-06", "Defendants' opposition to the preliminary injunction motion due at 5:00 p.m. (Nov 23 minute order)."),
            ("2026-12-07", "Plaintiffs' reply in support of the preliminary injunction motion due at 5:00 p.m. (Nov 23 minute order)."),
            ("2026-12-08", "ORDERED — preliminary injunction hearing at 10:00 a.m. in Courtroom 12 before Judge Reyes, with testimony from Jessica Bowron; the request for Kevin Griess was denied (Nov 23 minute order)."),
            ("2026-12-10", "Defendants' brief on whether an ethics investigation, including one conducted by a Special Master, is necessary, due 5:00 p.m. (Nov 20 minute order)."),
            ("2026-12-12", "The extended temporary restraining order expires, unless further extended or converted into a preliminary injunction (Nov 23 minute order). Also Plaintiffs' status report on whether they will respond to the special-master brief, due 5:00 p.m. (Nov 20 minute order)."),
            ("2026-12-21", "SUPERSEDED — the December 18 minute order granted ECF 196 and moved plaintiffs' Rule 56(d) motion to January 15, 2027. Defendants asked the court to rule on their stay motion (ECF 194) by this date."),
            ("2026-12-23", "Joint status report due under the December 12 preliminary injunction order (ECF 189): how Defendants intend to comply, a comparison of the course's historic seasonal schedule with the schedule to be in place January 15, 2027, and the operator's identity."),
            ("2026-12-30", "Plaintiffs' response to the special-master brief, if they file one, due 5:00 p.m. The December 9 minute order extended this from December 23."),
            ("2027-01-15", "East Potomac Golf Course must be operational for play on its historic seasonal schedule under the December 12 preliminary injunction order (ECF 189). Also due: Plaintiffs' Rule 56(d) motion in response to the summary judgment motion at ECF 75 (December 18 minute order)."),
        ],
    },
    "cadc": {
        "case": "PHANG v. BLANCHE, D.C. Cir. No. 26-5299 (consolidated with 26-5334 and 26-5389)",
        "docket_id": "74696600",
        "slug": "katie-phang-v-todd-blanche",
        "label": "Epstein files appeal (D.C. Circuit)",
        # The circuit does not use ECF numbers on its feed. Its entries carry
        # a CourtListener id instead, which is opaque and NOT an ECF number, so
        # labelling them "ECF 1208891769" would invent a docket number that
        # cannot be looked up. Say what the number actually is.
        "number_label": "Entry",
        "known": {
            1208881795: "NOTICE OF APPEAL (protective) -> appeal docketed as No. 26-5299.",
            1208881798: "CLERK'S ORDER [2189799] — initial submissions due 9/24/2026 (certificate as to parties, docketing statement, entry of appearance, procedural motions, appendix-deferral statement, statement of issues, transcript report, underlying decision); DISPOSITIVE motions due 10/9/2026; transcript status report every 30 days; and BRIEFING DEFERRED pending further order of the court.",
            1208890202: "CLERK'S ORDER [2194153] — 26-5334 CONSOLIDATED with 26-5299; the Aug 25 deadlines now govern both. This is why watching 26-5299 sees both appeals.",
            1208890756: "Entry of appearance — Michael Weisbuch for Appellant Blanche.",
            1208890787: "Entry of appearance — Samuel T. Ward-Packard for Appellee Phang.",
            1208890917: "MOTION [2194494] — Appellant's motion to STAY the underlying order pending appeal, and to expedite. The motion this watch exists to follow.",
            1208891196: "PER CURIAM ORDER [2194635] — Srinivasan (C.J.), Pillard and Pan. Appellee's response to the stay motion due Fri 9/25/2026 at 11:59 p.m.; any reply due Tue 9/29/2026 at 4:00 p.m. The ruling itself will be a new entry on this docket.",
            1208891675: "Docketing statement (Appellant).",
            1208891687: "Certificate as to parties, rulings and related cases (Appellant).",
            1208891716: "Transcript status report — all transcripts needed for the appeal complete; next report due 30 days out.",
            1208891719: "Statement of issues (Appellant).",
            1208891733: "Underlying decision from which the appeal arises (Appellant).",
            1208891742: "Statement of intent re appendix deferral — deferred.",
            1208891760: "Entry of appearance — Brendan Ballou for Appellee Phang.",
            1208891769: "Certificate as to parties, rulings and related cases (Appellee Phang).",
            1208892248: "PLAINTIFF-APPELLEE'S COMBINED MOTION TO DISMISS APPEAL NO. 26-5334 AND OPPOSITION TO THE STAY MOTION (Doc #2195149, 98 pp). Moves to dismiss the enforcement-order appeal as not appealable under § 1292(a)(1): the September 16 order did not 'actually change[] the legal relationship of the parties' and he was 'already bound' by the June 25 order, whose foreign-language direction is 'identical to the PI order's, save for the change in dates'. In the alternative the appeal is an attempt to 'embellish the PI record' with forfeited arguments. Opposes the stay on three grounds: the merits were conceded below, no record evidence of irreparable harm, and his conduct has been inequitable — a 'nine-month reprieve' from the statute and 'a three-month stay-by-defiance' of the order.",
            1208892754: "APPELLANT'S REPLY IN SUPPORT OF THE STAY MOTION AND RESPONSE TO THE MOTION TO DISMISS (Doc #2195401, 28 pp). Reframes the appeal as a question about whether Congress meant EFTA disputes to run through congressional oversight and the political process 'or through piecemeal litigation and judicial supervision', not about what the EFTA requires. Merits: the EFTA/FOIA scheme 'precludes judicial review' under 5 U.S.C. § 701(a)(1); cites proposed 'EFTA II' (which would add a private right of action) as evidence Congress did not intend private enforcement. Irreparable harm: 'Documents cannot be unreviewed or unproduced.' On the motion to dismiss: 'even if granted, it should not meaningfully impact the parties or the issues presented.' Asks to stay the June 25 and September 16 orders.",
            1208902811: "PER CURIAM ORDER [2200619] (Oct 28, 2026) — DENIES the motion for a stay pending appeal and REFERS Phang's motion to dismiss to the merits panel, directing the parties to address in their briefs the issues the motion raises rather than incorporate them by reference. On the stay: 'The government has not satisfied the stringent requirements for a stay pending appeal', citing Nken and the Circuit's handbook. 'In particular, the government has failed to show that it is irreparably harmed by merely initiating review of foreign-language documents under the Epstein Files Transparency Act', and production 'does not appear to be imminent'. Where the government does not dispute its obligation it would 'only produce documents that' it concludes 'must be disclosed by law', and disputes over redactions 'will need to be resolved through further litigation', which is not present harm. Before Chief Judge Srinivasan and Judges Pillard and Pan.",
            1208905667: "CLERK'S ORDER [2202070] (Nov. 5, 2026) — sets the merits briefing schedule: Appellant's brief due 12/15/2026; Appellee's brief due 01/14/2027; Appellant's reply brief due 02/04/2027; Deferred Appendix due 02/11/2027; Final Briefs due 02/25/2027. No PDF in the feed.",
            1208906185: "MOTION [2202342] filed by Appellant Blanche to EXPEDITE the case and to expedite ORAL ARGUMENT, 865 words, served November 6, 2026. The only entry that asks the circuit to move faster than the clerk's schedule. GRANTED by per curiam order on November 20, 2026 (entry 1208910015).",
            1208910015: "PER CURIAM ORDER [2204297] (Nov 20, 2026) — GRANTS the motion to expedite and resets the briefing schedule: Appellant's brief 12/04/2026; Appellee's brief 01/08/2027; Appellant's reply 01/25/2027; Deferred Appendix 01/29/2027; Final Briefs 02/03/2027. Directs the clerk to calendar oral argument 'on the first appropriate date in March 2027.' Before Judges Millett, Katsas and Rao. Replaces the clerk's 11/05 schedule (12/15 through 02/25).",
            1208912763: "JOINT MOTION [2205615] (Nov 30, 2026) by Blanche and Phang to consolidate appeal 26-5389 with 26-5299 and 26-5334 and to refer the motion for a stay pending appeal to the merits panel. States that the government moved for a stay in No. 26-5389 on November 23, which under the district court's order at ECF 64 triggered a temporary stay of the notes-publication order, and that the parties stipulate it remains in effect until the circuit resolves the stay motion. Asks that Phang's single consolidated brief be due January 8, 2027 and the reply January 25.",
            1208913829: "PER CURIAM ORDER [2206154] (Dec 1, 2026) — GRANTS the joint motion. Consolidates 26-5389 with 26-5299 and 26-5334; VACATES the November 24 deadlines in 26-5389; REFERS the stay motion to the merits panel; directs the parties to address the stay issues in their briefs rather than incorporate them by reference; and applies the November 20 briefing schedule to all three cases. Before Judges Henderson, Katsas and Pan.",
            1208915111: "APPELLANT BRIEF [2206812] (Dec 4, 2026), 8,300 words, filed by Michael Weisbuch for Blanche in 26-5299 and 26-5334 at 8:59 p.m. No PDF in the feed, so this registry has not read it.",
        },
        "calendar": [
            ("2026-09-25", "Appellee Phang's response to the motion for stay pending appeal due at 11:59 p.m. (per curiam order 9/23). A STAY GRANTED would pause the district court's foreign-language obligation; a denial leaves it live."),
            ("2026-09-29", "Any reply in support of the stay motion due at 4:00 p.m."),
            ("2026-10-09", "PASSED with nothing filed — no dispositive motion appears in the window (clerk order 8/25). Briefing is otherwise DEFERRED pending further order. The stay motion has been fully briefed since Sept. 29 and remains undecided."),
            ("2026-10-28", "DISCHARGED — the stay motion was DENIED by per curiam order (entry 1208902811) after 29 days, and Phang's motion to dismiss was referred to the merits panel. Briefing on the merits is what comes next; the docket sets no date for it."),
            ("2026-12-04", "DISCHARGED — the appellant's brief was filed as entry 1208915111, 8,300 words, at 8:59 p.m. The stay motion in No. 26-5389 is before the merits panel after the December 1 consolidation order, and the district court's temporary stay of the notes order holds until the court resolves it."),
            ("2027-01-08", "Appellee's brief due."),
            ("2027-01-25", "Appellant's reply brief due."),
            ("2027-01-29", "Deferred Appendix due."),
            ("2027-02-03", "Final briefs due. Oral argument is directed for the first appropriate date in March 2027; the clerk will fix the date later."),
        ],
    },
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def feed_url(case: dict) -> str:
    return f"https://www.courtlistener.com/docket/{case['docket_id']}/feed/"


def docket_url(case: dict) -> str:
    return f"https://www.courtlistener.com/docket/{case['docket_id']}/{case['slug']}/"


def fetch_feed(url: str) -> str:
    # --compressed: see scripts/check-quotes.py. A gzip-forcing host would make
    # this read mojibake, the "<entry" test below would fail, and a live docket
    # would be reported as unreadable — the false-negative that makes a watch
    # job useless.
    #
    # --retry: a stall is the failure this fetcher actually has, and one stall
    # used to cost that case up to 13 hours. On 2026-11-02 at 18:30 the Phang
    # feed returned curl exit 28 (operation timeout) after 30 s, which skipped
    # that case's watermark and left ECF 62 and 63 undelivered until the 07:30
    # run the next morning. The budget is not tight — the five feeds answer in
    # 0.27–1.03 s — so the fix is not a longer timeout but a second and third
    # attempt: curl retries timeouts and refused connections under --retry, so
    # a transient stall costs two seconds, and a feed that is genuinely down
    # still exits 28 and still raises the alert. The retry does not weaken that
    # contract; it separates "one slow response" from "the docket is
    # unreachable", which is the distinction a watch job has to get right.
    r = subprocess.run(
        ["curl", "-sL", "--compressed", "--retry", "2", "--retry-delay", "2",
         "--max-time", "30", "-A", USER_AGENT, url],
        capture_output=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"curl exit {r.returncode}")
    body = r.stdout.decode("utf-8", "replace")
    if "<entry" not in body:
        raise RuntimeError("feed contained no <entry> elements — shape changed?")
    return body


def parse_entries(xml: str) -> "list[dict]":
    """Return one record per feed entry, newest-last.

    Two kinds of entry are recognized and both are returned:

      * ECF-numbered entries — "Entry #50 in PHANG v. BLANCHE" — carry a
        numeric ECF number in the title and are keyed by it; and
      * minute entries — "Minute entry from 2026-09-19" — which carry no ECF
        number and are keyed by the opaque `minute-entry-<id>` id.

    Dropping the second kind used to be this script's quiet defect: in *Phang*,
    Judge Sullivan sets deadlines and schedules briefing by minute order, so a
    watcher blind to them would report a quiet docket on the days the case
    actually moved. The feed interleaves the two and sorts each newest-first.
    """
    out = []
    for block in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        date_m = re.search(r"<published>([^<]+)</published>", block)
        date = (date_m.group(1) if date_m else "")[:10]
        summ_m = re.search(r"<summary[^>]*>(.*?)</summary>", block, re.S)
        summary = re.sub(r"\s+", " ", summ_m.group(1) if summ_m else "").strip()
        # The document URL as the feed reports it. Captured rather than built:
        # this is a link the feed itself supplied, so it is an observed URL and
        # safe to cite, which a URL assembled from an ECF number would not be.
        # Entries with no RECAP copy (sealed, or not yet scraped) have none.
        doc_m = re.search(
            r'<link[^>]*href="(https://storage\.courtlistener\.com/[^"]+)"', block
        )
        doc = doc_m.group(1) if doc_m else None

        m = re.search(r"Entry #(\d+)", block)
        if m:
            num = int(m.group(1))
            summary = re.sub(
                r"^(?:MOTION|ORDER|NOTICE|RESPONSE|REPLY|MEMORANDUM|DECLARATION)[^.]{0,80}?\bby\s+"
                r"(?:[A-Z][A-Z.\s,'-]+,\s*){4,}",
                lambda mm: mm.group(0).split(" by ")[0] + " by [45 defendants] ",
                summary,
            )
            out.append({"kind": "entry", "num": num, "mid": None,
                        "date": date, "summary": summary[:400], "doc": doc})
            continue

        mid_m = re.search(r"minute-entry-(\d+)", block)
        if mid_m:
            out.append({"kind": "minute", "num": None, "mid": int(mid_m.group(1)),
                        "date": date, "summary": summary[:400], "doc": doc})
    return out


def _max_entry(entries: "list[dict]") -> int:
    return max((e["num"] for e in entries if e["kind"] == "entry"), default=0)


def _max_minute(entries: "list[dict]") -> int:
    return max((e["mid"] for e in entries if e["kind"] == "minute"), default=0)


def load_state() -> dict:
    if STATE.is_file():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_state(s: dict) -> None:
    STATE.write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")


def migrate_state(state: dict) -> dict:
    """Return the state in its per-case shape, converting the legacy flat file.

    The file used to hold one case at a single watermark:
    `{"last_entry": 91, "updated": "...", "case": "BEATTY v. TRUMP, ..."}`.
    That flat watermark is Beatty's — it is the only case the watcher had — so
    it migrates there rather than being discarded. Without this, adding a second
    case would either re-alert on Beatty's whole filing history (if the key
    were simply renamed) or force a manual first run, and the point of a
    watermark is that it survives a change to the file's shape.
    """
    if "dockets" in state:
        return state
    if "last_entry" in state:
        # `last_minute: None` rather than 0: the old watcher tracked no minute
        # entries at all, so 0 is not a watermark, it is the absence of one.
        # Recording 0 would make the next run report every minute entry in the
        # feed — Beatty's window currently holds 13 — as if it were a filing
        # burst that just happened.
        return {
            "dockets": {
                "beatty": {
                    "last_entry": int(state.get("last_entry", 0)),
                    "last_minute": None,
                    "updated": state.get("updated", ""),
                    "case": CASES["beatty"]["case"],
                }
            }
        }
    return {"dockets": {}}


def due_calendar(case: dict, today: str, horizon_days: int = 3) -> "list[tuple[str, str]]":
    """Calendar items due within the horizon, or already past but unreported."""
    out = []
    t0 = datetime.strptime(today, "%Y-%m-%d")
    for date, what in case["calendar"]:
        d = datetime.strptime(date, "%Y-%m-%d")
        delta = (d - t0).days
        if 0 <= delta <= horizon_days:
            tag = "TODAY" if delta == 0 else f"in {delta}d"
            out.append((f"{date} ({tag})", what))
    return out


def new_entries(entries: "list[dict]", last_entry: int, last_minute) -> "list[dict]":
    """Entries past either watermark — ECF-numbered by number, minute by id.

    A `last_minute` of None means the case has never tracked minute entries.
    The first time it does, those already in the feed are recorded silently
    instead of reported: they are history the watcher was not asked to follow
    yet, and reporting them would be a one-time false burst. From then on the
    watermark is an int and new minute entries report normally.
    """
    track_minutes = last_minute is not None
    lm = last_minute or 0
    out = []
    for e in entries:
        if e["kind"] == "entry":
            if e["num"] > last_entry:
                out.append(e)
        elif track_minutes and e["mid"] > lm:
            out.append(e)
    out.sort(key=lambda e: (e["date"], e["num"] or 10**9, e["mid"] or 0))
    return out


def describe(e: dict, known: "dict[int, str]", number_label: str = "ECF") -> str:
    if e["kind"] == "entry":
        note = known.get(e["num"]) or e["summary"][:200]
        return f"{number_label} {e['num']} ({e['date']}): {note}"
    return f"Minute entry ({e['date']}): {e['summary'][:200] or '(no summary)'}"


def deliver(title: str, body: str, quiet: bool) -> bool:
    """Two channels, matching alert-failure.sh: durable log + notification."""
    log = Path.home() / "Library" / "Logs" / "huffmanwrites-docket.log"
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(f"\n=== {_now()} ===\n{title}\n{body}\n")
    except Exception:
        pass
    if quiet:
        return True
    r = subprocess.run(
        ["/usr/bin/osascript",
         "-e", "on run argv",
         "-e", 'display notification (item 1 of argv) with title "Docket watch" '
               'subtitle (item 2 of argv) sound name "Glass"',
         "-e", "end run",
         body[:300], title],
        capture_output=True,
    )
    return r.returncode == 0


def watch(key: str, case: dict, state: dict, args) -> "tuple[int, bool, dict]":
    """Watch one case. Returns (exit_code, changed, updated_state)."""
    dockets = state.setdefault("dockets", {})
    cur = dockets.get(key, {})
    # First run for this case: record the watermark, do not alert on the whole
    # filing history. A missing key is the signal, so this keeps working when a
    # new case is registered without editing the state file by hand.
    first_run = "last_entry" not in cur
    last_entry = int(cur.get("last_entry", 0))
    # None (not 0) means this case has never tracked minute entries — see
    # migrate_state. 0 would be a real watermark and would flood the first run.
    last_minute = cur.get("last_minute")

    try:
        entries = parse_entries(fetch_feed(feed_url(case)))
    except Exception as exc:
        print(f"docket-watch [{key}]: ERROR: could not read feed: {exc}", file=sys.stderr)
        return 2, False, state

    if not entries:
        print(f"docket-watch [{key}]: ERROR: feed parsed to zero entries", file=sys.stderr)
        return 2, False, state

    newest = _max_entry(entries)
    newest_minute = _max_minute(entries)

    if args.status:
        wm_min = "untracked" if last_minute is None else last_minute
        print(f"docket-watch [{key}]: {case['case']}")
        print(f"  watermark : ECF {last_entry or '(unset)'} / minute {wm_min}")
        print(f"  newest    : ECF {newest or '(none)'} / minute {newest_minute or '(none)'}")
        print(f"  feed      : {feed_url(case)}")
        print(f"  docket    : {docket_url(case)}")
        return 0, False, state

    today = datetime.now().strftime("%Y-%m-%d")
    cal = due_calendar(case, today)

    if first_run:
        if not args.dry_run:
            cur["last_entry"] = newest
            cur["last_minute"] = newest_minute
            cur["updated"] = _now()
            cur["case"] = case["case"]
            dockets[key] = cur
        print(f"docket-watch [{key}]: first run — watermark set to "
              f"ECF {newest} / minute {newest_minute}; {len(cal)} calendar item(s) within 3 days")
        for when, what in cal:
            print(f"  {when}: {what}")
        return 0, False, state

    new = new_entries(entries, last_entry, last_minute)

    if not new and not cal:
        if not args.quiet:
            wm_min = "untracked" if last_minute is None else last_minute
            print(f"docket-watch [{key}]: no new filings "
                  f"(watermark ECF {last_entry} / minute {wm_min}; "
                  f"newest ECF {newest} / minute {newest_minute})")
        return 0, False, state

    lines = []
    if new:
        n_ecf = sum(1 for e in new if e["kind"] == "entry")
        n_min = len(new) - n_ecf
        bits = []
        if n_ecf:
            bits.append(f"{n_ecf} ECF filing(s)")
        if n_min:
            bits.append(f"{n_min} minute entr{'y' if n_min == 1 else 'ies'}")
        lines.append(f"{' and '.join(bits)} new in {case['case']}:")
        for e in new:
            lines.append("  " + describe(e, case["known"], case.get("number_label", "ECF")))
    if cal:
        lines.append("Calendar due:")
        for when, what in cal:
            lines.append(f"  {when}: {what}")
    body = "\n".join(lines)

    head = new[-1] if new else None
    if head:
        title = f"{case['label']}: " + (
            f"ECF {head['num']}" if head["kind"] == "entry" else "minute order"
        )
    else:
        title = f"{case['label']}: deadline approaching"

    print(f"docket-watch [{key}]: {'CHANGE' if new else 'DEADLINE'}\n{body}")

    if args.dry_run:
        print(f"\ndocket-watch [{key}]: --dry-run, watermark unchanged")
        return 0, bool(new), state

    ok = deliver(title, body, args.quiet)
    if not ok:
        print(f"docket-watch [{key}]: ERROR: delivery failed", file=sys.stderr)
        return 3, bool(new), state

    if not args.no_update:
        cur["last_entry"] = max(last_entry, newest)
        # (last_minute or 0): when None, the case is being brought under minute
        # tracking for the first time, so the newest minute in the feed becomes
        # the watermark and the history behind it is never reported.
        cur["last_minute"] = max(last_minute or 0, newest_minute)
        cur["updated"] = _now()
        cur["case"] = case["case"]
        dockets[key] = cur

    return 0, bool(new), state


def report_window(key: str, case: dict, args, feed_xml: "str | None" = None) -> "dict":
    """Return everything filed in a date window, for the weekly report.

    Read-only: this mode never touches state. It answers a different question
    from the watch loop — not "what is new since I last looked" (a watermark)
    but "what is in the last N days" (a window). The distinction matters because
    a watermark is a single point and cannot be re-derived after the fact, while
    a window can be recomputed from the feed at any time. The weekly report must
    survive a missed run, so it is built on the recomputable one.

    `feed_xml` is the test seam: pass a feed to exercise the window logic
    without a network call.

    `truncated` is the honest-reporting guard: the feed serves a fixed number of
    entries (about 30), so a case that files heavily can fill the window with
    less than N days of history. When the oldest entry in the feed is NEWER than
    the window start, the feed cannot prove the window is complete, and the
    report says so rather than presenting a partial week as a full one.
    """
    entries = parse_entries(feed_xml if feed_xml is not None else fetch_feed(feed_url(case)))
    today = args.today or datetime.now().strftime("%Y-%m-%d")

    if args.since:
        start = args.since
    else:
        start = (
            datetime.strptime(today, "%Y-%m-%d") - timedelta(days=args.days - 1)
        ).strftime("%Y-%m-%d")

    in_window = [e for e in entries if start <= e["date"] <= today]
    # Chronological, oldest first: a report is read forward, and the feed's own
    # newest-first order would bury the first filing of the week at the bottom.
    in_window.sort(key=lambda e: (e["date"], e["num"] or 0, e["mid"] or 0))
    oldest = min((e["date"] for e in entries), default=None)
    truncated = bool(oldest and oldest > start)

    # Calendar items split by direction: what the window covered, and what the
    # week ahead holds. A weekly report has to do both — the past week is the
    # news, the next week is why the reader cares.
    upcoming_to = (
        datetime.strptime(today, "%Y-%m-%d") + timedelta(days=args.ahead)
    ).strftime("%Y-%m-%d")
    covered = [(d, w) for d, w in case["calendar"] if start <= d <= today]
    ahead = [(d, w) for d, w in case["calendar"] if today < d <= upcoming_to]

    return {
        "key": key,
        "case": case["case"],
        "label": case["label"],
        "docket": docket_url(case),
        "feed": feed_url(case),
        "window": [start, today],
        "feed_oldest": oldest,
        "truncated": truncated,
        "entries": [
            {"ecf": e["num"], "minute_id": e["mid"], "date": e["date"],
             "kind": e["kind"],
             "number": None if e["num"] is None else f"{case.get('number_label', 'ECF')} {e['num']}",
             "doc": e.get("doc"),
             "note": describe(e, case["known"], case.get("number_label", "ECF"))}
            for e in in_window
        ],
        "calendar_covered": [{"date": d, "what": w} for d, w in covered],
        "calendar_ahead": [{"date": d, "what": w} for d, w in ahead],
    }


def render_report(reports: "list[dict]", days: int) -> str:
    """Render the window reports as markdown, for the weekly-report agent."""
    out = []
    for r in reports:
        start, end = r["window"]
        out.append(f"## {r['label']}")
        out.append("")
        out.append(f"*{r['case']}* — {r['docket']}")
        out.append("")
        n = len(r["entries"])
        if r["truncated"]:
            out.append(
                f"**Coverage warning:** the feed's oldest entry is "
                f"{r['feed_oldest']}, NEWER than this window's start "
                f"({start}). The feed serves a fixed number of entries, so it "
                f"cannot prove the window is complete. Say so in the report "
                f"rather than presenting a partial week as a full one."
            )
            out.append("")
        out.append(f"**Filed in the window ({start} to {end}): {n}**")
        out.append("")
        if n:
            for e in r["entries"]:
                doc = f" ([PDF]({e['doc']}))" if e.get("doc") else ""
                out.append(f"- {e['date']} — {e['note']}{doc}")
        else:
            out.append("- Nothing filed in this window. That is a finding, not a gap: say so plainly.")
        out.append("")
        if r["calendar_covered"]:
            out.append("**Calendar dates inside the window:**")
            out.append("")
            for c in r["calendar_covered"]:
                out.append(f"- {c['date']}: {c['what']}")
            out.append("")
        if r["calendar_ahead"]:
            out.append("**Calendar ahead:**")
            out.append("")
            for c in r["calendar_ahead"]:
                out.append(f"- {c['date']}: {c['what']}")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Watch the site's federal dockets.")
    ap.add_argument("--case", action="append", choices=sorted(CASES),
                    help="restrict to one case (repeatable; default: all)")
    ap.add_argument("--dry-run", action="store_true", help="report but change nothing")
    ap.add_argument("--no-update", action="store_true", help="report, keep watermarks")
    ap.add_argument("--quiet", action="store_true", help="only report on change")
    ap.add_argument("--status", action="store_true", help="show watermarks and newest entries")
    ap.add_argument("--report", action="store_true",
                    help="print a window report (markdown) instead of watching; read-only")
    ap.add_argument("--days", type=int, default=7,
                    help="window length in days for --report (default 7)")
    ap.add_argument("--since", metavar="YYYY-MM-DD",
                    help="window start for --report; overrides --days")
    ap.add_argument("--ahead", type=int, default=7,
                    help="how many days of calendar to look ahead for --report (default 7)")
    ap.add_argument("--today", metavar="YYYY-MM-DD",
                    help="treat this as today for --report (testing; default: the real date)")
    ap.add_argument("--json", action="store_true", help="machine-readable output for --report")
    args = ap.parse_args()

    keys = args.case or sorted(CASES)

    if args.report:
        reports = []
        for key in keys:
            try:
                reports.append(report_window(key, CASES[key], args))
            except Exception as exc:
                print(f"docket-watch [{key}]: ERROR: could not read feed: {exc}", file=sys.stderr)
                return 2
        if args.json:
            print(json.dumps({"days": args.days, "reports": reports}, indent=2))
        else:
            print(render_report(reports, args.days))
        return 0

    state = migrate_state(load_state())

    worst = 0
    for key in keys:
        rc, _changed, state = watch(key, CASES[key], state, args)
        worst = max(worst, rc)

    # Persist once, after every case has been checked: a single run that reads
    # both dockets should leave one consistent state file, not two writes racing
    # the next scheduled run.
    if not args.dry_run and not args.status:
        save_state(state)

    return worst


if __name__ == "__main__":
    sys.exit(main())
