---
title: "The Road Most People Drove"
description: "Three videos count thirty languages that lost to C and to Java. The losing is not the interesting part. The survival of the ideas, under other names and without the credit, is."
date: 2026-12-23T03:41:00-06:00
lastmod: 2026-12-23T03:41:00-06:00
author: Philip Huffman
hero_desktop: "img/articles/200-programming-languages_16x9.webp"
hero_mobile: "img/articles/200-programming-languages_4x5.webp"
hero_alt: "A single gold-lit incision runs across a black marble slab from edge to edge, while dozens of faint pale survey lines carved into the stone beside it stop short and lead nowhere, against a deep midnight navy void."
hero_caption: "One line was cut and everyone drove it. The rest are still in the stone."
tags:
  - essays
  - programming
  - history
featuredOnHome: true
draft: false
---

There is a programming language in which almost nobody has shipped a product, and its compiler research runs inside the virtual machine under every Java program you have ever executed.

Self was built in the late 1980s by David Ungar and Randall Smith, first at Xerox PARC and then at Stanford: objects without classes, prototypes that clone, a live programming environment, and a research problem that mattered more than the language, which was how to make an extremely dynamic language run fast. The team solved it with type feedback, polymorphic inline caching, and adaptive recompilation. The language itself fell quiet around 1995. The techniques did not. ([Self](https://en.wikipedia.org/wiki/Self_(programming_language)))

In 1991 the Self group moved to Sun Microsystems. Urs Hölzle, who had written the Self compiler, joined David Griswold and Lars Bak at a startup called LongView Technologies, trading as Animorphic Systems, to rebuild Smalltalk with optional static typing on the same machinery. Sun bought the company in 1997, pointed the team at Java, and the team released HotSpot, which is still the reference Java virtual machine. ([Strongtalk](https://en.wikipedia.org/wiki/Strongtalk); [HotSpot](https://en.wikipedia.org/wiki/HotSpot_(virtual_machine)))

So the line runs from a research language with a small devoted following into the runtime that made Java's performance claims true. Nothing in Sun's sales story said so. That is the argument of a three-part series from the YouTube channel Gadget Afterlife, and it is a better argument than the framing suggests.

## Thirty entries, twenty-eight languages

The series is eighty-four minutes across three videos published between 8 and 15 November 2026: ten languages that lost to C, ten more that a comment section insisted the first video had missed, and ten that lost to Java. ([10 Programming Languages That Lost to C And Why They Deserved Better](https://www.youtube.com/watch?v=OSIo6usiCmY); [10 More Languages That Lost to C — The Ones You Said I Missed](https://www.youtube.com/watch?v=H1chUXkn2Qw); [10 Programming Languages That Lost to Java](https://www.youtube.com/watch?v=5BONcQ_alDs))

Thirty entries, twenty-eight distinct languages, because Smalltalk and Oberon each appear twice. The thesis repeats in all three: C and Java did not win on merit. They won on placement. C was designed to write Unix, not to last fifty years, and it was present when the territory was claimed. Java arrived in 1995 with Sun's sales force behind it, a cross-platform runtime the web suddenly needed, and procurement committees making ten-year platform decisions on the strength of a support contract.

A third video is promised for the names neither list carried, among them Prolog, ML, Rexx and COBOL.

## Three ways to lose

The first video sorts its ten by cause, and the sorting is the useful part.

**Economics.** PL/I was IBM's 1964 attempt to unify scientific and business computing in one language, with dynamic storage, exceptions and multitasking, and it had a genuine procurement mandate behind it. Then the minicomputer and the microcomputer arrived, and the compiler would not fit in 64 kilobytes. Forth, from Charles Moore in 1970, packed a language, a compiler and an operating system into a few kilobytes and flew on spacecraft; memory became cheap, density stopped being a virtue, and the standard arrived in 1994, long after the decision had been made without it.

**Platform capture.** BCPL, Martin Richards's 1967 language from Cambridge, is C's direct ancestor: typeless, compact, implementable in eight kilobytes. C added types and structures and took the name. PL/M, Gary Kildall's 1973 language for the Intel 8008, was the first high-level language for a microprocessor, and CP/M was written in it; it was tied to one processor family, and CP/M lost the operating system to DOS.

**Problems the industry would not admit it had.** Mesa, at Xerox PARC in the mid-1970s, had definition and implementation modules, cross-module type checking, exceptions and concurrency roughly a decade before the market wanted any of them, and it never left the Star workstation. Eiffel, Bertrand Meyer's 1986 language, put preconditions, postconditions and class invariants inside the code as design by contract; the industry chose external testing and discipline instead, and the gap has not fully closed. Erlang had isolated processes, message passing and supervision trees in 1986, and Ericsson banned its use in new products in February 1998, citing a preference for non-proprietary languages, before open-sourcing it within the year. The industry needed the actor model in 2004, when the clock stopped getting faster and the cores started multiplying. ([Erlang](https://en.wikipedia.org/wiki/Erlang_(programming_language)))

Ada deserves its own paragraph, because it is the one language in the series with the full apparatus of a state behind it. The Department of Defense required its use for software from 1991, after a design competition that the language won on the merits. Compilers were expensive and slow, waivers became routine, and C took the systems work anyway. Ada survives where the cost of failure is measured in lives, in avionics and rail signalling, which is a real victory and a narrower one than its sponsors intended. ([Ada](https://en.wikipedia.org/wiki/Ada_(programming_language)))

Coral 66, from the Royal Radar Establishment in 1964, had already run that experiment. The British Ministry of Defence made it a standard in 1971, complete with compiler accreditation by test suite; Ada displaced it, and C displaced Ada outside the safety-critical core. Each mandate obsoleted its predecessor, and none of them outlived the procurement fashion that carried it.

## What the winner absorbed

The third video is the pointed one, because its ten lost to Java, and Java's best ideas were in the room before 1995.

Smalltalk had a bytecode virtual machine, a class browser and a live debugger at Xerox PARC fifteen years earlier, and the debt was acknowledged inside Sun while staying out of the marketing. Modula-3, from DEC and Olivetti in 1988, had garbage collection, a type-safe foreign interface, threads and exceptions, and it is named in Java's own white papers. Delphi shipped a visual component designer and a fast native compiler in 1995, six years before enterprise Java caught up; Anders Hejlsberg, who built Turbo Pascal and then Delphi at Borland, left for Microsoft in 1996, where he designed C#. ([Anders Hejlsberg](https://en.wikipedia.org/wiki/Anders_Hejlsberg))

Visual Basic is the case that stings. The series puts its users at about eighty million within four years of the 1991 release, which was the shortest distance from an idea to a working prototype that the era produced, and serious programmers dismissed it as not a real language. The series calls that objection circular, and it is right: the type system was genuinely permissive, and the cultural verdict followed from the permissiveness rather than from any independent measure of the result.

Then there is Self, which brings the argument home. The language lost. The compiler that was built to make it fast became the reason a Java program could approach the speed of C.

## Why this is not a tragedy

The temptation is to read thirty entries as an indictment, thirty good ideas murdered by marketing. The series resists that reading, and its resistance is what makes it worth the eighty-four minutes.

Adoption is a coordination problem. Languages are chosen by committees, taught by professors, priced by vendors and paid for by organisations that will live with the choice for a decade. On that axis, design quality is nearly irrelevant next to distribution, sponsorship and timing, which is a description of the market and not a conspiracy inside it. The corollary that each video arrives at is not that the losers were robbed but that the ideas almost always win, eventually and in something else's name.

For anyone who writes software for a living, three habits follow.

Read the genealogy of a new tool before adopting it. Almost nothing in this trade is new, and the older name usually tells you what the failure modes will be.

Argue about distribution and migration cost, and not only about design, because that is the axis on which the decision will actually be made. A better language that nobody can hire for loses to a worse one that ships with the operating system, every time, and the loss is not a moral failure of the audience.

And take credit seriously. Credit decides what the next generation learns to copy, and a discipline that forgets where its ideas came from will spend its time reinventing them at full price.

## The same thing is happening now

Go's channels are Occam's channels, and Occam was CSP made structural by David May at Inmos in 1983, with the Transputer underneath it. JavaScript and Lua run Self's prototype model. Multiple dispatch and macros, which Julia, TypeScript and Rust now sell as modern, were Dylan's argument in 1992, before the Newton was cancelled. Python added optional type hints only a decade ago, three decades after Pascal taught a generation what a type is.

The newest layer is harder to place and worth watching for the same reason. Code generation is trained on the code that exists, which means it is trained on the road and not on the map. When a model recommends a pattern, it recommends the one with the most examples behind it, and the most examples will always belong to the language that won. That is an argument, not a measurement, and I would rather state it as one.

## The map and the road

The image the third video lands on is cartographic, and it is the right one.

These languages were maps drawn before the territory was inhabited. They described object models, formal contracts, prototype inheritance, embedded scripting and radical simplicity, and the industry spent thirty years building roads through the parts of the map that turned out to be true. Java was not the map. Java was the road that most people drove.

The map is still in the drawer, and most of its lines are still right.

## Sources

- Gadget Afterlife. (2026, November 8). *10 Programming Languages That Lost to C And Why They Deserved Better* [Video]. YouTube. https://www.youtube.com/watch?v=OSIo6usiCmY
- Gadget Afterlife. (2026, November 14). *10 More Languages That Lost to C — The Ones You Said I Missed* [Video]. YouTube. https://www.youtube.com/watch?v=H1chUXkn2Qw
- Gadget Afterlife. (2026, November 15). *10 Programming Languages That Lost to Java* [Video]. YouTube. https://www.youtube.com/watch?v=5BONcQ_alDs
- Wikipedia. *Self (programming language).* https://en.wikipedia.org/wiki/Self_(programming_language)
- Wikipedia. *Strongtalk.* https://en.wikipedia.org/wiki/Strongtalk
- Wikipedia. *HotSpot (virtual machine).* https://en.wikipedia.org/wiki/HotSpot_(virtual_machine)
- Wikipedia. *Erlang (programming language).* https://en.wikipedia.org/wiki/Erlang_(programming_language)
- Wikipedia. *Ada (programming language).* https://en.wikipedia.org/wiki/Ada_(programming_language)
- Wikipedia. *Anders Hejlsberg.* https://en.wikipedia.org/wiki/Anders_Hejlsberg

*PRH | [huffmanwrites.org](https://www.huffmanwrites.org) | © Philip Huffman*
