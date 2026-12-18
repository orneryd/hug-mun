# AI-generated study · Which participant did what?

Codex · 18 December 2026 · Authored controls and previously inspected BEAM temporal questions · Independent review pending

**The parser recovered 16 omitted subjects in the controls. It did not improve the BEAM answer score.** The most informative failure was a date assigned to an earlier action when the same sentence also mentioned a future appointment.

[Protocol](protocol.md) · [Methods, proofs and replay](methods.md) · [Previous speaker study](../temporal-provenance/README.md)

## The difference a subject makes

| Statement | First action | Second action |
|---|---|---|
| I picked up my bike and paid for the repair. | I picked it up | I paid |
| We picked up my bike and she paid for the repair. | A group picked it up | The person called “she” paid |
| Mara and I picked up the bike and paid. | Mara and I picked it up | The same group paid |

The records preserve the literal participant expressions. “She” does not identify a particular person. Group membership is unknown for “we”. The conjunction alone establishes no event order.

## Controlled results

| Rule | Exact examples | Correct action records |
|---|---:|---:|
| Require an explicit subject on every action | 25/40 | 45/61 |
| Let an adjacent action reuse the last eligible subject | 40/40 | 61/61 |

[All examples](controls.csv). These cases were written by the implementer before coding. Exactness here covers participant labels, verbs, local calendar days and sequence links. It does not measure general language comprehension.

A [separate test](revised/transfer.csv) added the same action to each of 29 previously selected BEAM snippets. It recovered the correct actor and date in 26/29 shared-subject cases and 29/29 changed-subject cases. Three shared-subject cases were withheld after a scheduled predicate. This test used artificial continuations.

## Original conversations

| Local measure | Prior | Add separate actions | Replace overlapping dates |
|---|---:|---:|---:|
| Original rubric | 133/200 | 133/200 | 133/200 |
| Corrected-v1 rubric | 133.5/200 | 133.5/200 | 133.5/200 |
| Endpoints in cited turns | 21 | 21 | 20 |
| Correct cited elapsed pairs | 1 | 1 | 1 |

[Scores](revised/scores.csv) · [Paired comparisons](revised/paired-scores.csv) · [Question records](revised/credit.csv)

The importer proposed 3,042 actions. Of 939 with inherited subjects, 11 met the date and participant filters. Three of those had their full supporting sentence visible in a question packet. No additional complete pair resulted. These counts measure parser output, with no independent accuracy labels.

### Why a citation disappeared

One speaker accepted an introduction and had a call scheduled for April 21. The previous record attached April 21 to accepting the introduction. A question about the call matched that record because both actions occurred in the same passage. Removing the misplaced date lost a citation hit.

A [separate appointment lookup](appointments.csv) recovered the call as scheduled. It required the right participant and a visible date. It did not count the call as attended. This was a post hoc test on a known failure. The existing reader had already earned full credit.

## Next experiment

Separate the date of making a plan, the intended date of the activity and the eventual occurrence. Test those three questions independently against rescheduling and cancellation. For “I cleaned and repaired the bike on Friday”, also keep a possible shared date distinct from a confirmed date for each individual action.

## Failure outside the controls

“I ordered soup and grilled cheese” produced a second action for grilling. A [review flag](modifiers-plan.md) caught both additional object-list examples. It also flagged one of two intended new actions and one of the 16 valid inherited actions in the original controls. On BEAM it flagged [118 of 939](modifier-counts.csv) inherited candidates, including two of the 11 dated candidates and none of the three visible ones. These counts measure potential review load. We have no independent labels for the 118. Keep ambiguous readings available for review.
