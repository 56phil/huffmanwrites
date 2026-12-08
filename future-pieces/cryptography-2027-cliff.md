# Working outline — the cryptography calendar essay

Status: outline. No draft prose yet.
Working title: **Two Clocks on the Fifteenth of March**
Alternates: *The Deadline Was 2030 Until It Wasn't* · *The Quiet Cliff*

Target: ~2,600 words, `/posts/essays/`.

---

## The premise changed on 02DEC26

The essay I proposed on 08DEC26 was "the cliff is 2030, not 2027." That is no longer the true story, and the sources say so plainly. In the first week of December 2026 the private operators moved their own deadlines to 2027 while the federal documents kept saying 2030, 2031 and 2035.

So the thesis is not a correction of the reader's calendar. It is that **the calendar and the work came apart**, and the gap is the essay:

> The cliff was never a date. It is a queue — and the two documents that set the date are now behind the people who have to climb it.

This also keeps it clear of *The 2027 Wall*. That piece is a forecast about a market cracking on a schedule. This is reporting about commitments that already moved, plus an argument about why the government's dates and the operators' dates are not the same kind of object.

---

## Structure

### 1. Opening: two clocks strike the same day (~300 words)

15MAR27 is the date both a lifetime rule and a trust rule take effect, from two bodies that did not coordinate:

- CA/Browser Forum: maximum TLS certificate validity drops from 200 to 100 days, and domain/IP validation data reuse drops to 100 days. Primary: TLS BR §6.3.2 and §4.2.1 — `2027-03-15 | Maximum validity period of Subscriber Certificates is 100 days.`
- Chrome: stops trusting any TLS chain containing an ECDSA P-256 (secp256r1) CA key. Full-page interstitial after that date. Chrome Root Program says ~330 subordinate CA certs and 3 roots are affected, ~25% of unexpired Chrome-trusted TLS certificates.

Neither is a quantum deadline. Both are real, both are operational, and both are three months out. Then the turn: the quantum-adjacent deadline that everyone quoted as 2030 moved to 2027 in a week. Which date is the cliff?

### 2. What happened in the first week of December (~450 words)

Chronological, with dates, no adjectives:

- 02DEC26 — ONCD/NSA/CISA joint statement: American frontier-model companies "disclosed discoveries that impact the security of some cryptography currently in use"; assessment is that these "do not present an immediate and widespread threat"; industry and government should "expeditiously upgrade."
- 02DEC26 — NSA press release: NSS owners, operators and vendors should "immediately accelerate" transition to PQC; cites "recent discoveries" alongside quantum; no new deadlines in the advisory.
- 03DEC26 — Cloudflare moves "fully post-quantum" from 2029 to 2027; Q1 2027 first Merkle Tree Certificates; Q2 2027 PQ JWTs, TLS and SSH; end-2027 all products and infrastructure, and critical vendors required to comply.
- 03DEC26 — Chrome announces the P-256 CA distrust for 15MAR27 and says it will accelerate MTCs.
- 03DEC26 — Let's Encrypt targets MTC general availability in early February 2027.
- 05DEC26 — OpenAI and Anthropic: researchers separately "found weaknesses in some of the cryptography that protects the internet"; weaknesses are in the mathematics and "have always existed"; do not affect NIST's PQC standards; not an immediate threat; their own migration moves to the first half of 2027.

Table of the commitments, which is the section's spine:

| Who | Was | Now | Date |
| --- | --- | --- | --- |
| Cloudflare | 2029 | fully post-quantum | end 2027 |
| OpenAI / Anthropic | "several years out" | own systems migrated | 1H 2027 |
| Let's Encrypt | unspecified | MTC general availability | early Feb 2027 |
| Chrome | — | P-256 CA keys distrusted | 15MAR27 |
| CA/B Forum | 200-day certs | 100-day certs | 15MAR27 |

### 3. What the government's documents actually say (~400 words)

- EO 14412, 22JUN26: HVAs and high-impact systems to PQC key establishment by 31DEC30 and signatures by 31DEC31 (§4(b)); NIST's own migration pilot "completed no later than December 31, 2027" (§4(c)); FAR proposed rule within 180 days — 19DEC26, by arithmetic from the order's own date (§6(c)); CISA cryptographic bill of materials guidance within 270 days (§5(d)).
- OMB M-26-15, 24JUN26: phases — 2026–2027 strategy/inventory, 2027–2028 pilots, 2028–2030 prioritized migration, 2031 signatures, 2035 full migration. TLS 1.3 support no later than 02JAN30. "Ensure all systems are cryptographically agile."
- NIST IR 8547 final, 27OCT26: all quantum-vulnerable public-key algorithms deprecated after 2030, disallowed after 2035; ML-KEM-768 named default; HQC FIPS in development.

The point of the section: the state wrote the outer boundary, correctly and on the record, and the outer boundary is 2035. Everything earlier is either a category of system (HVA, high-impact) or a private commitment.

### 4. Why the two calendars cannot be the same object (~350 words)

Not a complaint about government; a structural observation, each element sourced:

- An operator changes a library and a certificate chain. An agency changes an inventory it does not have, a procurement it has not written, a validation it has not scheduled, and for identity, a card population on a replacement cycle.
- M-26-15 says it outright: systems incapable of supporting PQC or hybrid cryptography "must be identified and given priority for replacement or decommissioning."
- EO 14412 §6(b) orders CMVP process changes to accelerate validation — an admission that the validation queue is on the critical path.
- NIST IR 8547 states the historical baseline: algorithm standardization to full integration takes 10 to 20 years.

The inversion to state cleanly: the private sector is now the leading edge and the federal schedule is the trailing edge, which is the opposite of the usual regulatory story. That is a claim, so it gets three concrete instances (Cloudflare, Chrome, Let's Encrypt), not an adjective.

### 5. What is known, what is asserted, what is rumour (~400 words)

This section is the prime directive made visible, and it is the reason to trust the rest of the piece.

- Known and published: the joint statement, the NSA release, six company commitments, Chrome's policy change, the CA/B Forum rule.
- Asserted but not specified: the government says discoveries "impact the security of some cryptography currently in use" and names no company, algorithm, curve, or key size. OpenAI and Anthropic say the weaknesses "have always existed," are unrelated to the PQC standards, and are not an immediate threat.
- Explicitly not claimed by the primary sources: that RSA or P-256 is broken. Chrome's post does not say it, does not name a discovery, and cites "increased urgency."
- Rumour, not evidence: the FT's reported attribution (RSA-2048 not compromised, per two people familiar), Schneier's secondhand report that P-256 is broken, the CEO's "assume anything that uses RSA or elliptic curve." None of these is a primary source, and the essay must say so rather than repeat them as fact.
- The honest sentence: the largest cryptographic migration in the web's history is now being scheduled against a finding nobody has published. That is not a scandal; it is how coordinated disclosure works. It is also why the essay does not tell the reader what was found.

### 6. Why 2027, specifically (~350 words)

- Harvest-now is not a future problem: the traffic recorded in 2026 is what gets read when the mathematics or the machine arrives. Cloudflare states the ordering: encryption first because recorded traffic can be decrypted later; authentication second because a future break does not open past conversations — and then says AI research is why authentication moved forward anyway.
- The December shift was mostly about **authentication** — certificates, signatures, CA keys — which is the half the 2030/2031 split had deliberately deferred.
- The 15MAR27 pair is the operational rehearsal: 100-day lifetimes and P-256 CA distrust force the ecosystem to demonstrate it can rotate at speed before the post-quantum certificates arrive.
- Consequence: an organisation that cannot reissue a certificate inside 100 days will not complete a PQC migration inside any deadline, whatever date it writes in the plan.

### 7. Close: the only date you control (~400 words)

- A deadline is a statement about other people's behaviour. The 2035 disallowance is a promise by NIST about NIST's standards. The 2027 commitments are promises by six organisations about themselves. Neither tells you where your own cryptography is.
- "Cryptographic agility" is the documents' term for the discipline: inventory, configuration over hard-coding, cipher-suite negotiation, agile key management. M-26-15's Appendix A spells it out; that is the controllable half.
- The test is not which date you believe. It is whether you can name every place your systems assume RSA, P-256, or a 90-day certificate — and whether replacing them is a config change or a project.
- Last line should land on the queue, not the cliff: the date has moved twice in a decade and will move again; the inventory does not move unless someone makes it.

---

## Verified sources

Every URL below was fetched on 08DEC26 and the quoted wording was read from it. Dates are publication dates.

**Primary — government**

1. Executive Order 14412, *Securing the Nation Against Advanced Cryptographic Attacks*, 22JUN26.
   https://www.whitehouse.gov/presidential-actions/2026/06/securing-the-nation-against-advanced-cryptographic-attacks/
   Supports: 31DEC30 key establishment, 31DEC31 signatures, NIST pilot by 31DEC27, FAR proposed rule at 180 days, CMVP acceleration, cryptographic BOM guidance.

2. OMB M-26-15, *Execution of the Migration to Post-Quantum Cryptography*, 24JUN26.
   https://www.whitehouse.gov/wp-content/uploads/2026/06/m-26-15-execution-of-the-migration-to-post-quantum-cryptography.pdf
   Supports: five phases and their years, TLS 1.3 by 02JAN30, cryptographic agility requirement, "replacement or decommissioning," hybrid architecture guidance.

3. NIST IR 8547, *Transition to Post-Quantum Cryptography Standards*, final, 27OCT26.
   https://csrc.nist.gov/pubs/ir/8547/final · PDF: https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
   Supports: deprecated after 2030, disallowed after 2035; ML-KEM-768 default; HQC in development; 10–20 year historical integration timeline.

4. NIST, *NIST Report Provides Guidelines for Transition to Post-Quantum Cryptography Standards*, 27OCT26.
   https://www.nist.gov/news-events/news/2026/10/nist-report-provides-guidelines-transition-post-quantum-cryptography
   Supports: the plain-language statement that the report phases algorithms out and that hybrid is accommodated.

5. NIST, *NIST Releases First 3 Finalized Post-Quantum Encryption Standards*, 13AUG24.
   https://www.nist.gov/news-events/news/2024/08/nist-releases-first-3-finalized-post-quantum-encryption-standards
   Supports: FIPS 203/204/205 and the algorithms they came from; "within a decade" as the threat estimate.

6. ONCD / NSA / CISA, *Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities*, 02DEC26.
   https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities
   PDF: https://www.whitehouse.gov/wp-content/uploads/2026/12/Encryption-Statement.pdf
   Supports: "disclosed discoveries that impact the security of some cryptography currently in use"; "do not present an immediate and widespread threat"; "expeditiously upgrade."

7. NSA, *NSA Advises Immediate Transition to Post-Quantum Cryptography to Protect National Security Systems*, 02DEC26.
   https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/
   Supports: "immediately accelerate"; "adversaries are already collecting encrypted information"; CNSA 2.0 named; six action items; no new dates.

**Primary — standards and industry**

8. Cloudflare, *Project Quantum Leap: Cloudflare will be fully post-quantum in 2027*, 03DEC26.
   https://blog.cloudflare.com/project-quantum-leap
   Supports: 2029 → 2027; the four milestones; 73% of browser connections already PQ-encrypted; "authentication could come second… AI-accelerated research changed that"; critical vendors mandated.

9. Google Chrome Security Team, *Keeping HTTPS Connections Safe in Chrome*, 03DEC26.
   https://blog.google/security/keeping-https-connections-safe-in-chrome/
   Supports: 15MAR27 P-256 CA distrust; full-page interstitial; CNSA 1.0 recommendation; hybrid ML-KEM advice; MTC direction. Does **not** say P-256 is broken.

10. Chrome Root Program, *Chrome will soon block certificate chains that include P-256 CA keys*, 03DEC26.
    https://groups.google.com/a/ccadb.org/g/public/c/E4M_IG6VT_o
    Supports: ~330 subordinate CAs, 3 roots, 8 CA owners, ~25% of unexpired trusted certificates; exact enforcement time 00:00:00 UTC 15MAR27; "moving this date earlier" reserved.

11. OpenAI and Anthropic, *Joint statement … on recent advances in cryptography*, 05DEC26.
    https://openai.com/index/joint-statement-recent-advances-cryptography/
    https://www.anthropic.com/news/joint-statement-cryptography
    Supports: weaknesses "have always existed"; do not affect NIST PQC standards; not an immediate threat; migration to 1H 2027 with critical systems earlier.

12. Let's Encrypt, *Cryptographic Algorithm Plans and Recommendations*, 03DEC26.
    https://letsencrypt.org/2026/12/03/crypto-algorithms.html
    Supports: MTC general availability targeted early Feb 2027; ML-DSA; ECDSA roots/intermediates at 384-bit; P-384 and RSA-3072 recommendations.

13. CA/Browser Forum, TLS Baseline Requirements, §4.2.1 and §6.3.2.
    https://github.com/cabforum/servercert/blob/main/docs/BR.md
    Ballot SC-081v3: https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/
    Supports: 200 days 15MAR26–15MAR27; 100 days 15MAR27–15MAR29; 47 days after 15MAR29; validation reuse on the same schedule.

14. Cloudflare, *Automatic Key Exchange…*, 08SEP26.
    https://blog.cloudflare.com/automatic-key-exchange-for-origins/
    Supports the origin gap: ~12.8% of origins support PQ key agreement; ~33% of scanned domains preferred X25519MLKEM768. Useful for section 4's claim that edge adoption is not end-to-end adoption.

---

## Claims to verify before drafting, or cut

- **CNSA 2.0 "new acquisitions must comply starting 2027."** Reported by Breaking Defense on 02DEC26, not read from an NSA schedule page. Either fetch the CNSA 2.0 FAQ/timeline and cite it, or drop the line.
- **FT report that the discoveries "did not compromise RSA-2048."** Paywalled; cited secondhand by an aggregator. If used, it is "reported," with the publisher named, not a claim of fact.
- **Schneier's secondhand report that P-256 is broken.** Not a primary source and not verified. Mention only as an example of what the record does not establish — or omit.
- **Let's Encrypt 64-day lifetime from Feb 2027.** From secondary coverage of a different post; fetch the Let's Encrypt post before citing.
- **"27.5% of November 2026 TLS certificates were signed by a P-256 issuing CA."** A reader comment plus secondary reporting; use Chrome Root Program's own ~25% figure instead.

## Claims deliberately not made

- That RSA, ECDSA, or P-256 has been broken.
- That the government's 2030/2031 dates have been formally changed. They have not; the joint statement says efforts were "further accelerated," and no document moves the compliance dates.
- That OpenAI or Anthropic have published the finding. They explicitly have not.
- Any prediction of when a cryptographically relevant quantum computer arrives.

---

## Reader action (for the close, ~100 words)

The essay should say plainly that **almost nothing in this is the reader's to do**, because that is the argument: the work belongs to the institutions the reader depends on. Then three tiers, each one sentence:

- **Everyone:** keep the browser and operating system current. An up-to-date browser already negotiates hybrid ML-KEM with a provider that has turned it on; no setting to change, nothing to buy.
- **Anyone with a website:** before 15MAR27, confirm no CA certificate in the chain uses an ECDSA P-256 key, and confirm renewal is automated. Chrome's post tells operators how to check; a managed host will usually handle both.
- **Federal contractors:** the FAR proposed rule required by EO 14412 §6(c) is due around 19DEC26. The public comment period is the one place an ordinary reader's voice enters the schedule.

And what does **not** change: passwords, two-factor codes, AES, and end-to-end encrypted messaging. This migration is about the handshake and the certificate, not the vault. Saying so prevents the essay from feeding a panic it did not establish.

## Production notes

- Frontmatter: `draft: false`, `featuredOnHome: true`, `lastmod`, `hero_desktop`/`hero_mobile`/`hero_alt`/`hero_caption`, tags `essays, cryptography, technology, risk`. New plate number; next free in `static/img/articles/`.
- Closing attribution line, exact canonical form.
- `## Sources` in house form, every entry dated.
- Run before publishing: `check-links.py --file --online --titles`, `check-quotes.py --file`, `check-emdashes.py --file`, `check-prepositions.py --file`, `check-report-frontmatter.py --file`.
- This piece expires. It should get an `essay-watch` entry for three triggers: a published algorithm break, a formal change to the 2030/2031 dates, and Chrome moving 15MAR27 earlier (it reserved that right explicitly).
