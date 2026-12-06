#!/bin/bash
# A direction that belongs to ONE Weekly Satire installment and to no other.
#
# The runner sources this and appends whatever it prints for the installment's
# date to the writer's prompt; the normal case is that it prints nothing.
#
# Why here and not in skills/weekly-satire.md: the skill is read on every run of
# an open-ended weekly series, so a tone written into it would apply every Monday
# for the rest of the series. A dated case cannot outlive its date, and it can be
# exercised without running the job — `bash scripts/satire-edition-note.sh
# 2026-12-07` prints the note, `... 2026-12-14` prints nothing. Tested in
# TestSatireEditionNote (scripts/test_gates.py), which pins both the copy and the
# fact that it stops after its own date.
#
# Keep the note in the writer's own terms: what changes, how far it reaches, and
# what does not change. A tone note may not weaken a single sourcing rule; the
# fetched page is still the only licence to assert.
satire_edition_note() {
    case "${1:-}" in
        2026-12-07)
            cat <<'NOTE'
TWO DIRECTIONS FOR THIS INSTALLMENT, AND FOR NO OTHER.

FIRST, THE SUBJECT. Philip, 2026-12-06: he hopes the piece is about Jensen
Huang's week on Capitol Hill. Take it as the subject: the House Foreign Affairs
and China Select Committee interview of December 1 and 2, 2026, and the Senate
Banking Committee hearing of December 3, 2026. It is inside the seven-day window
the brief requires, so the subject rule is satisfied rather than stretched.

Read the reporting yourself and cite only pages you fetched, each with its own
publication date in the Sources list. Every fact still comes from a fetched
page; do not fill a gap from memory because the story is famous. The brief's
thin-week rule is not waived: if the record genuinely cannot carry the piece at
the standard this job demands, write the shorter piece or abort rather than
invent. The target remains the conduct and the record. The affair is part of the
testimony and may be named where it bears on the conduct; the brief's rule
against mocking appearance, family, or anything a person cannot choose still
governs.

SECOND, THE TONE. Philip, 2026-12-06: "Add a dose of sarcasm."

What that means in this brief's terms. Sarcasm is praise that the record is
about to refute. State the compliment flatly, in the same serious register the
brief asks for, and let the fetched fact reverse it inside the same paragraph.
The reader should see the reversal coming and enjoy it arriving. If the
paragraph ends without the record having turned the praise against itself, cut
the praise or move the fact that does the turning.

A dose, not a bath. Carry the sarcastic register in the opening and the closing;
leave the middle in the plain, deadpan voice the brief describes. One sustained
ironic frame beats a piece in which every sentence winks, and the flat passages
are what make the irony legible in print, where a raised eyebrow cannot help.

Rules that do not change, not by one word. Every factual claim remains true,
sourced, and traceable to a page you fetched; the sarcasm is framing, never a
licence to assert something false even as a joke. No invented quotation, number,
name, or date may carry a joke. Target the conduct and the record, never the
man's appearance, his family, or anything he cannot choose. Do not announce the
sarcasm: no asides, no labels, no exclamation points, no explaining the joke.

Two failures to avoid. Sarcasm so dry that the paragraph reads as sincere, and
sarcasm so constant that it becomes noise. The brief's own test still governs:
take the joke out and the paragraph must remain true; put the joke in and a
reader who disagrees with you must still see exactly what you did.

Nothing else in skills/weekly-satire.md changes for this piece.
NOTE
            ;;
    esac
}

# CLI: print the note for the date given (empty when there is none).
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
    satire_edition_note "${1:-}"
fi
