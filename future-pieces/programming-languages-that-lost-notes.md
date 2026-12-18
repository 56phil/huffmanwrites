# Programming Languages That Lost: playlist notes

Source: [Programming Languages That Lost](https://www.youtube.com/playlist?list=PLDFynuQ4coCo),
channel **Gadget Afterlife**, three videos, 84 minutes total, published 8–15 November 2026.
Notes taken 17DEC26 from the videos' own English auto-captions (fetched with `yt-dlp`, the
`en-orig` track), not from a summary or a secondhand account. Speech recognition garbles a
few names (`Pharaoh` is Pharo, `Modular two` is Modula-2, `PLM` is PL/M, `TCL` is Tcl); the
spellings here are the standard ones. View counts are as read on 17DEC26 and will drift.

| # | Title | Length | Published | Views |
|---|---|---|---|---|
| 1 | [10 Programming Languages That Lost to C, And Why They Deserved Better](https://www.youtube.com/watch?v=OSIo6usiCmY) | 25:36 | 8 Nov 2026 | 37,714 |
| 2 | [10 More Languages That Lost to C: The Ones You Said I Missed](https://www.youtube.com/watch?v=H1chUXkn2Qw) | 28:34 | 14 Nov 2026 | 8,806 |
| 3 | [10 Programming Languages That Lost to Java](https://www.youtube.com/watch?v=5BONcQ_alDs) | 30:03 | 15 Nov 2026 | 2,983 |

## The argument all three make

C and Java did not win on merit; they won on **placement**. C was "designed to write Unix,"
not to last fifty years. It won because it was present when the territory was claimed. Java
arrived in 1995 with Sun's sales force, a cross-platform runtime the web suddenly needed, and
procurement committees making ten-year platform decisions.

The corollary, stated at the end of each video: **the ideas almost always win, in something
else's name.** Every language covered was technically right and lost the market, the
conversation, or the credit. "They did not lose. They were simply followed by people who did
not know they were following."

## Video 1: ten that lost to C (1964–1986)

Three acts: lost to economics, lost to platform capture, then lost to problems the industry
would not admit it had for twenty or thirty years.

| Language | What it got right | Why it lost |
|---|---|---|
| **ALGOL 68** (1968, IFIP, van Wijngaarden) | Orthogonality, modes and coercions, a formally rigorous specification | Only about six full implementations; "won the specification sheet and lost the department budget" |
| **Pascal** (1970, Wirth, ETH Zurich) | Strong typing, structured control flow, teaching clarity; Turbo Pascal at $49.95 in 1983 | No foothold in the systems layer, since C shipped with Unix and the IBM PC; survived through Delphi |
| **BCPL** (1967, Richards, Cambridge) | C's direct ancestor: typeless, compact, implementable in 8 KB | C added types and structures; BCPL receded without credit |
| **PL/I** (1964, IBM) | Unified scientific and business computing, dynamic storage, exceptions, multitasking; a real procurement mandate | Minicomputer and microcomputer arrived; the compiler was too large for 64 KB machines |
| **Modula-2** (1978, Wirth) | Pascal's clarity plus modules, separate compilation, low-level device access; ran natively on the Lilith workstation | The market never asked the question; influenced Ada strongly; succeeded by Modula-3 |
| **Ada** (1980, DoD, Ichbiah at CII Honeywell-Bull) | Strong typing, exceptions, tasking, packages; the Steelman competition and a genuine mandate | Compilers expensive and slow, waivers routine; the DoD rescinded the mandate in 1997; survives in avionics and rail |
| **CLU** (1975, Liskov, MIT) | Data abstraction, iterators in the modern sense, exceptions integrated into the type system | Research and teaching only, never commercially distributed |
| **Simula 67** (1967, Dahl and Nygaard, Norwegian Computing Center) | The class, inheritance, the coroutine: the root document of object-oriented programming | C++ was the vehicle; both authors died months before their 2001 Turing Award |
| **Erlang** (1986, Ericsson; Armstrong, Virding, Williams) | Actors, isolated processes, supervision trees; the AXD301 switch at "nine nines" availability | Ericsson banned it internally in 1998, reversed in 1999; the industry needed it only when multi-core arrived around 2004 |
| **Forth** (1970, Moore, Kitt Peak) | A whole language, compiler and operating system in kilobytes; Voyager, fig-Forth ported to many architectures | Memory became cheap, so density stopped being a virtue; ANS Forth (1994) arrived after the decision |

Closing point: ALGOL 68 gave the field its standards vocabulary, Pascal gave two generations
their first coherent mental model of a program, CLU gave iterators, Simula gave classes,
Erlang gave the actor model. ALGOL 68 survives in one developer's interpreter (ALGOL 68
Genie), Pascal in Free Pascal and Lazarus, Erlang at WhatsApp and Discord, Forth in the Open
Firmware of every PowerPC Mac.

## Video 2: ten more, the viewer-suggested list

Framed as "right about things that took the industry decades to rediscover; some of them are
still right; none of them won." Counted down 10 to 1.

| Language | What it got right | Why it lost |
|---|---|---|
| **Coral 66** (1964, Royal Radar Establishment, Malvern) | Real-time embedded design: no dynamic allocation, recursion prohibited to prevent stack overflow; UK MoD standard in 1971, with compiler accreditation by test suite | Displaced by Ada, which was itself displaced by C outside the most safety-critical work; a chain of mandates, each making the previous one obsolete |
| **Bliss** (c. 1970, CMU; Wulf, Russell, Habermann) | Expression-based, coroutines, exceptions, powerful macros; explicit dot dereference keeping pointer-versus-value visible | DEC's corporate language from 1975 (OpenVMS utilities in Bliss-32); had no constituency once DEC declined |
| **PL/M** (1973, Gary Kildall, Intel 8008) | First high-level language for a microprocessor; CP/M was written in it | Tied to one processor family, no portability; CP/M lost to DOS |
| **ALGOL W** (1966, Wirth and Hoare, Stanford) | Records, the `while` statement, the `case` construct; became Pascal's direct ancestor | Lost the vote to ALGOL 68, so the whole Wirth line descends from a rejected proposal. Also introduced the null reference, "Hoare's billion-dollar mistake" |
| **Mesa** (mid-1970s, Xerox PARC) | Definition and implementation modules, cross-module type consistency, exceptions, concurrency, all a decade early | Never left Xerox (the Star workstation); Wirth's 1976 sabbatical there produced Modula-2's modules, and departing staff seeded Modula-3 |
| **Occam** (1983, Inmos, David May, advised by Hoare) | CSP made structural: channels, no shared state, concurrency visible in the source | The Transputer died when Inmos was sold to Thorn EMI; Go has the channels |
| **Oberon** (1987, Wirth and Gutknecht, ETH Zurich) | Language plus operating system built by "part-time programmers," compiled in under ten seconds | The 1990s wanted more features faster; a 2013 revision ran on Wirth's own RISC design |
| **APL** (Iverson, APL\360 in 1966) | Array-at-a-time operations; one line where other languages need a loop; Iverson's 1979 Turing Award | Required its own keyboard; the PC keyboard standardized and wrote it off. The thinking lives in J, K, NumPy |
| **Smalltalk** (Xerox PARC, first interpreter 1972; Kay, Ingalls, Goldberg) | Objects, messages, a live environment, the graphical interface, the mouse | Smalltalk-80 was expensive and memory-hungry; Jobs's December 1979 visit took the ideas to the Mac and Objective-C; Pharo and Squeak still run |
| **Lisp** (1958–1960, McCarthy, MIT) | Garbage collection, the REPL, recursion as a first-class feature, code and data in one form | Lost the Lisp-machine market to the AI winter; survived in Emacs Lisp, Scheme, Common Lisp, Clojure |

Its verdict on the pair of videos: after twenty entries, "the right language's ideas almost
always win, eventually, in something else's name." A third video is promised for the names
neither list carried: **Prolog, ML, Rexx, COBOL**.

## Video 3: ten that lost to Java

The most pointed of the three. Java's best ideas were in the room before 1995, and the
marketing flattened the genealogy. Sun's own designers acknowledged the debts in interviews
and white papers; the debts did not appear in the marketing.

| Language | What it got right | Why it lost |
|---|---|---|
| **Smalltalk** | Object model, bytecode virtual machine (P-code), class browser, live debugger; all running at PARC fifteen years before Java | Acknowledged inside Sun, absent from the sales story; price, memory, and the retraining it demanded |
| **Eiffel** (1986, Meyer) | Design by contract: preconditions, postconditions, class invariants inside the code | The industry chose external testing and discipline; the gap "has not fully closed" |
| **Modula-3** (1988, DEC and Olivetti; Cardelli, Nelson) | Garbage collection, a type-safe foreign interface, modules, threads, exceptions; named explicitly in Java's white papers | DEC's structural decline; the project ended with the Compaq acquisition in 1998 |
| **Delphi / Object Pascal** (1995, Borland, Hejlsberg) | Visual component designer, component marketplace, fast native compiler; six years before enterprise Java caught up | Procurement wanted support contracts, consulting firms and IBM, not the better tool; Hejlsberg left and built C# |
| **Visual Basic** (1991, Cooper and Microsoft) | About 80 million users within four years; the shortest distance from idea to working prototype that era produced | Dismissed as "not a real language"; the type system was genuinely permissive, the cultural objection circular |
| **Dylan** (1992, Apple, Newton) | Infix Lisp: macros, multiple dispatch, optional typing | The Newton was cancelled before launch; Julia, TypeScript and Rust's macros rediscovered the features |
| **Self** (1987, Ungar and Smith, Stanford) | Prototypes instead of classes; JavaScript and Lua now run the model | Retired in the mid-1990s, but the team moved to Sun and built inline caching and adaptive optimization into **HotSpot**, the JVM that made Java's benchmarks competitive |
| **Oberon** (1988, Wirth) | Roughly 4,000 lines for a language and an operating system; complexity as institutional failure | The industry chose features; "the argument has not been answered, only deferred" |
| **Tcl** (1988, Ousterhout, Berkeley) | A glue language designed to be invisible: embeddable, Expect, Cisco IOS, EDA and semiconductor test | Condescended to as a "string language"; still running in network equipment nobody updates |
| **Sather** (1990, ICSI Berkeley, IXI team) | Eiffel's contracts plus the performance Eiffel lacked; open-sourced with a GNU compiler | Cumulative momentum: by the mid-1990s the object-oriented decision was made, and "the purchasing committees had already left the room" |

## What the series is actually about

The three videos are one essay in installments. Design quality is nearly irrelevant to
adoption next to **distribution, sponsorship and timing**, and the industry's habit of
absorbing an idea while discarding its source is not a tragedy but the normal mechanism. The
strongest single example is Self: a language almost nobody uses, whose compiler work lives
inside the JVM that ran every Java program you have ever executed.

The metaphor the third video lands on is cartographic. These languages were maps drawn before
the territory was inhabited, describing object models, formal contracts, prototype
inheritance, embedded scripting and radical simplicity that the industry spent thirty years
building roads through. Java was not the map; Java was the road that most people drove.
