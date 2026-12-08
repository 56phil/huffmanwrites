---
title: "Two Clocks on the Fifteenth of March"
description: "Two unrelated certificate rules take effect on March 15, 2027. In the first week of December, the post-quantum deadline moved from 2030 to 2027. The calendar and the work came apart."
date: 2026-12-08T09:00:00-06:00
author: Philip Huffman
lastmod: 2026-12-08T13:10:00-06:00
draft: false
featuredOnHome: true
hero_desktop: "img/articles/173-two-clocks_16x9.webp"
hero_mobile: "img/articles/173-two-clocks_4x5.webp"
hero_alt: "Two thick discs of pale Parian marble, carved as blank clock faces with slender gold hands, rest at an angle in a midnight-navy void; a blade of amber light rises through the seam between them."
hero_caption: "Two dials, one hour, and a light that belongs to neither."
tags:
  - essays
  - technology
  - cryptography
  - risk
---

On March 15, 2027, two clocks strike at once, and neither of them has anything to do with quantum computers.

The first belongs to the CA/Browser Forum, the body that writes the rules for public TLS certificates. Since March 15, 2026, a certificate has been allowed to live 200 days. On March 15, 2027, the ceiling falls to 100 days, and the validation data behind the certificate may be reused for 100 days as well. In March 2029 the ceiling falls again, to 47 days ([Baseline Requirements, §6.3.2](https://github.com/cabforum/servercert/blob/main/docs/BR.md), March 31, 2026).

The second belongs to Google. From 00:00:00 UTC on the same date, Chrome will reject any TLS certificate whose chain to a trusted root contains a CA certificate with an ECDSA P-256 key. Affected sites get a full-page interstitial. The Chrome Root Program counted roughly 330 subordinate CA certificates and three roots behind that change, operated by eight CA owners, covering about 25 percent of the unexpired certificates Chrome trusts ([Chrome Root Program](https://groups.google.com/a/ccadb.org/g/public/c/E4M_IG6VT_o), December 3, 2026).

One of those clocks is a rule the Forum adopted with Google's vote. The other is a decision Google made about its own browser. They were not designed together, and they land on the same morning.

Neither is a quantum deadline. Both are ordinary housekeeping in the sense that shortening a certificate and replacing one are things the web does constantly. But the pair says something the quantum argument usually takes years to say: the certificate is the part of the system that moves first, because the certificate is the part with an external clock.

The Chrome change is smaller than the headline. More than 99 percent of the affected certificates were already due to expire before the enforcement date, so most sites will age out of the problem on their own. The work that remains is at the CA layer, where 330 intermediate certificates have to be replaced, and it is the CA owners who carry it. A site operator's job is to confirm that no certificate in the chain carries a P-256 CA key, and to let automated renewal do the rest.

Then there is the fact that should stop a reader. The post-quantum deadline everyone had been quoting was not March 15, 2027. It was 2030, or 2031, or 2035, depending on which document you read. In the first week of December 2026, the companies that run the internet moved their own dates to 2027.

## The week the calendar moved

On December 2, 2026, the Office of the National Cyber Director, the National Security Agency, and the Cybersecurity and Infrastructure Security Agency issued a joint statement. American companies developing frontier models, the statement said, had "disclosed discoveries that impact the security of some cryptography currently in use." The agencies' assessment, made with those companies, was that the advances "do not present an immediate and widespread threat to that cryptography." They called on industry and government to work together and "expeditiously upgrade our digital infrastructure and cybersecurity capabilities" ([ONCD, NSA, and CISA](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities), December 2, 2026).

The same day, the NSA told the owners and operators of National Security Systems to "immediately accelerate" their transition to post-quantum cryptography. "Adversaries are already collecting encrypted information to decrypt once the capabilities become available," its release said ([NSA](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/), December 2, 2026).

Neither document names a company, an algorithm, a curve, or a key size.

The next morning, Cloudflare moved its target. The company had said it would be fully post-quantum by 2029; it now says the end of 2027. Merkle Tree Certificates in the first quarter, post-quantum tokens and TLS and SSH across internal and customer interfaces by the second quarter, every product and its infrastructure by the end of the year, and critical vendors required to follow. "When we started upgrading to post-quantum cryptography in 2016, the reason was quantum computers," the company wrote. "AI-accelerated research has given us a second reason, and a reason to move faster" ([Cloudflare](https://blog.cloudflare.com/project-quantum-leap), December 3, 2026).

That same morning, Google announced the P-256 CA distrust and said it would accelerate work on Merkle Tree Certificates ([Chrome Security Team](https://blog.google/security/keeping-https-connections-safe-in-chrome/), December 3, 2026). Let's Encrypt said it was aiming to make Merkle Tree Certificates generally available in early February 2027 ([Let's Encrypt](https://letsencrypt.org/2026/12/03/crypto-algorithms.html), December 3, 2026).

On December 5, OpenAI and Anthropic said that researchers at both companies, while testing unreleased models, had separately "found weaknesses in some of the cryptography that protects the internet." The weaknesses, they said, are in the underlying mathematics and "have always existed," do not affect NIST's post-quantum standards, and "aren't an immediate threat to the public." They reported them to the government. They also moved their own migration: "from several years out to the first half of 2027 with critical systems finishing migration earlier" ([OpenAI and Anthropic](https://openai.com/index/joint-statement-recent-advances-cryptography/), December 5, 2026).

Read the commitments together:

| Who | Before | After |
| :--- | :--- | :--- |
| Cloudflare | fully post-quantum in 2029 | fully post-quantum by the end of 2027 |
| OpenAI and Anthropic | several years out | own systems by the first half of 2027 |
| Let's Encrypt | no post-quantum date | Merkle Tree Certificates in early February 2027 |
| Chrome | no distrust date | P-256 CA keys distrusted March 15, 2027 |
| CA/Browser Forum | 200-day certificates | 100-day certificates March 15, 2027 |

Not one of those dates is 2030.

## Where the documents actually point

The federal schedule did not move, and it is worth stating precisely what it says, because the precise version is more defensible than the summary.

Executive Order 14412, signed June 22, 2026, directs agencies to transition high-value assets and high-impact systems to post-quantum key establishment by December 31, 2030, and to post-quantum signatures by December 31, 2031. It gives NIST's own migration pilot until December 31, 2027. It sets the Federal Acquisition Regulatory Council a 180-day deadline to publish a proposed rule, which from June 22 is December 19, 2026, and orders the Cryptographic Module Validation Program to accelerate its processes ([Executive Order 14412](https://www.whitehouse.gov/presidential-actions/2026/06/securing-the-nation-against-advanced-cryptographic-attacks/), June 22, 2026).

The implementing memorandum, M-26-15, divides the work into five phases: strategy and inventory through 2027, pilots in 2027 and 2028, prioritized key establishment from 2028 to 2030, signature migration in 2031, and full migration in 2035. It requires TLS 1.3 support no later than January 2, 2030, and it repeats one instruction after two of its phases: "Ensure all systems are cryptographically agile" ([OMB M-26-15](https://www.whitehouse.gov/wp-content/uploads/2026/06/m-26-15-execution-of-the-migration-to-post-quantum-cryptography.pdf), June 24, 2026).

NIST's transition report, published October 27, 2026, sets the outer boundary. Every quantum-vulnerable public-key algorithm in NIST's standards is deprecated after 2030 and disallowed after 2035. ML-KEM is the key-establishment replacement; HQC is the alternative, with a standard still in development ([NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final), October 27, 2026).

The report also supplies the number that explains the whole argument. Historically, the journey from standardizing an algorithm to integrating it fully into information systems "can take 10 to 20 years."

## Why the two calendars cannot be one

This is not a story about a slow government and a fast industry, although it is easy to read that way. It is a story about two different kinds of object.

An operator changes a library, a certificate, and a configuration. An agency changes an inventory it may not have, a procurement it has not written, a validation it has not scheduled, and, for identity, a card population on a replacement cycle measured in years. M-26-15 says the quiet part in a single sentence: systems incapable of supporting post-quantum or hybrid cryptography "must be identified and given priority for replacement or decommissioning." That is a euphemism for buying new hardware.

The order anticipates the bottleneck. It directs NIST to revise the validation program's processes so that modules implementing post-quantum algorithms can be validated faster. When the government writes "accelerate validations" into an executive order, the queue is on the critical path.

So the two calendars are not competing. One is a promise about NIST's own standards, and the other is a set of promises companies made about themselves. What changed in December is that the second kind of promise got much more ambitious, which makes the first kind look slow without being wrong.

There is a caveat, and it matters. Even the leaders are only partly migrated. Cloudflare reports that 73 percent of browser-generated connections to its network use post-quantum encryption, but those connections still authenticate with classical certificates. On the server side, the picture is worse: Cloudflare measured 12.8 percent of origin servers supporting post-quantum key agreement in September, up from half a percent in 2023 ([Cloudflare](https://blog.cloudflare.com/automatic-key-exchange-for-origins/), September 8, 2026). A modern browser talking to a modern edge is not the same thing as a modern internet.

## Known, asserted, and neither

The most important sentence in the December record is the one the government did not write.

What is established: a joint statement, an NSA advisory, three company announcements, a browser policy, and a rule from the certificate forum. What is asserted but unspecified: that discoveries "impact the security of some cryptography currently in use," with no company, algorithm, curve, or key size named. What is denied: an immediate and widespread threat. What the companies say: the weaknesses have always existed, do not affect the post-quantum standards, and are not an immediate danger to the public.

What is not in the primary record at all is the claim that a specific algorithm has been broken. Chrome's announcement does not say P-256 is broken. It cites "increased urgency," names no discovery, and gives a policy date. OpenAI and Anthropic do not say which mathematics they found. The government does not say what it was told.

The vacuum filled within hours. A secondhand claim that the curve had been broken circulated widely. A newspaper was reported to have learned that the discoveries did not compromise RSA-2048. A chief executive told his followers to assume that anything using RSA or elliptic curves was affected. None of that is a primary source, and this essay does not treat it as one.

That restraint is not fastidiousness. It is the difference between a reader who can act and a reader who has been frightened. The published record supports one conclusion: the organizations that understand the problem best are moving faster than they said they would, and they are not telling the public why in any detail. Everything beyond that is inference, and it should be labeled as such.

## Why 2027 is the year that matters

The reason the calendar moved is not that quantum computers arrived. It is that the second half of the migration turned out to matter sooner than the schedule assumed.

Cloudflare explains the ordering better than anyone else does. Encryption came first because someone can record encrypted traffic today and store it until they find a way to break it. Traffic that must stay private for years needs post-quantum key establishment now, even if nothing can read it yet. Authentication seemed less urgent, because breaking a signature in the future does not open a conversation that already happened. "So authentication could come second," Cloudflare wrote, "as long as it was done before anyone could break it. AI-accelerated research changed that."

The December shift is therefore mostly about certificates, signatures, and certificate authorities: the authentication half, which the 2030 and 2031 split had deliberately deferred. That is also why the certificate dates moved first. A certificate depends on a browser, a CA, and a root program agreeing, and none of the three can move alone.

March 15, 2027 is the rehearsal. One hundred days is not much longer than a quarter, and a chain with a P-256 CA key will fail in the most widely used browser on the planet on a fixed morning. An organization that cannot reissue a certificate inside 100 days will not complete a post-quantum migration inside any deadline it writes into a plan.

## The queue

A deadline is a statement about other people's behavior. The 2035 disallowance is a promise by NIST about NIST's standards. The 2027 dates are promises a handful of companies made about themselves. Neither tells you where your own cryptography is.

The documents have a name for the part you control: cryptographic agility. M-26-15 defines it as the ability to switch algorithms with minimal disruption, then lists what that requires. Modern libraries with pluggable providers. Configuration instead of hard-coded algorithm names. Protocols that negotiate cipher suites. Key management that can hold more than one kind of key. None of that is a date. All of it is a decision.

The test is not which date you believe. The test is whether you can name every place your systems assume RSA, P-256, or a 90-day certificate, and whether replacing them is a configuration change or a project. An organization that cannot answer that question does not have a deadline problem. It has an inventory problem, and the dates will keep arriving whether it is ready or not.

For most readers, the honest answer is that none of this is theirs to do. Keep the browser and the operating system current: an up-to-date browser already negotiates hybrid ML-KEM with any provider that offers it, and there is nothing to buy. If you run a website, confirm before March 15 that no CA certificate in your chain uses a P-256 key and that renewal is automated; a managed host will usually handle both. If you sell to the federal government, the FAR proposed rule is due around December 19, and the comment period is the one place an ordinary voice reaches the schedule. Passwords, two-factor codes, AES, and end-to-end encrypted messaging do not change. This migration is about the handshake and the certificate, not the vault.

The date has moved twice in a decade, and it will move again. The queue does not move unless someone makes it.

## Sources

CA/Browser Forum. (2026, March 31). *Baseline Requirements for the Issuance and Management of Publicly-Trusted TLS Server Certificates*, v2.2.6, §6.3.2. https://github.com/cabforum/servercert/blob/main/docs/BR.md

Chrome Root Program. (2026, December 3). *Chrome will soon block certificate chains that include P-256 CA keys*. https://groups.google.com/a/ccadb.org/g/public/c/E4M_IG6VT_o

Cloudflare. (2026, December 3). *Project Quantum Leap: Cloudflare will be fully post-quantum in 2027*. https://blog.cloudflare.com/project-quantum-leap

Cloudflare. (2026, September 8). *Automatic Key Exchange: faster, post-quantum secure origin handshakes for 45 billion daily connections (and counting)*. https://blog.cloudflare.com/automatic-key-exchange-for-origins/

Executive Office of the President. (2026, June 22). *Securing the Nation Against Advanced Cryptographic Attacks* (Executive Order 14412). https://www.whitehouse.gov/presidential-actions/2026/06/securing-the-nation-against-advanced-cryptographic-attacks/

Google Chrome Security Team. (2026, December 3). *Keeping HTTPS Connections Safe in Chrome*. https://blog.google/security/keeping-https-connections-safe-in-chrome/

Let's Encrypt. (2026, December 3). *Cryptographic Algorithm Plans and Recommendations*. https://letsencrypt.org/2026/12/03/crypto-algorithms.html

National Institute of Standards and Technology. (2026, October 27). *Transition to Post-Quantum Cryptography Standards* (NIST IR 8547). https://csrc.nist.gov/pubs/ir/8547/final

National Security Agency. (2026, December 2). *NSA Advises Immediate Transition to Post-Quantum Cryptography to Protect National Security Systems*. https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/

Office of Management and Budget. (2026, June 24). *M-26-15: Execution of the Migration to Post-Quantum Cryptography*. https://www.whitehouse.gov/wp-content/uploads/2026/06/m-26-15-execution-of-the-migration-to-post-quantum-cryptography.pdf

Office of the National Cyber Director, National Security Agency, and Cybersecurity and Infrastructure Security Agency. (2026, December 2). *Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities*. https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities

OpenAI and Anthropic. (2026, December 5). *Joint statement from OpenAI and Anthropic on recent advances in cryptography*. https://openai.com/index/joint-statement-recent-advances-cryptography/

*PRH | [huffmanwrites.org](https://www.huffmanwrites.org) | © Philip Huffman*
