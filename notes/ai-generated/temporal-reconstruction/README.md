# AI-generated results · Can Luna rebuild individual assertions?

Codex · 19 December 2026 · Exposed BEAM temporal questions and fictional reports · Independent review pending

**Keep the original passage and use reconstructed claims as leads.** The checked importer recovered 17 of 170 rejected source and day matches. It also displaced useful selections. No additional verified elapsed-time answer resulted.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Predictions](proposals.csv) · [Review of all 17 recoveries](inspection.csv)

## Same passages, different ingestion

Each method saw the same 200 questions, up to 24 user turns and 16,000 characters each. Of those questions, 195 had source mappings for both sides. One side is one endpoint of a requested interval.

| Method | Recovered / 170 | Both dates retained / 195 | Selected expected source / 390 | Selected other source / 390 |
|---|---:|---:|---:|---:|
| Earlier parser | 0 | 7 | 35 | 15 |
| Add Luna proposals | 134 | 92 | 44 | 41 |
| Add checked claims | 17 | 16 | 32 | 23 |
| Isolate a later clause and protect existing selections¹ | 17 | 16 | 35 | 24 |

¹ [Exploratory changes](amendment.md) after seeing the primary results. [Primary counts](results/summary.csv) · [Paired comparisons](results/paired.csv) · [Follow-up](isolated/summary.csv)

A recovery requires a compatible day in a listed source passage. It does not establish which action owns the date. Of the 17 checked recoveries, [two were classified as occurrences](results/audit.csv). The other 15 were plans or time constraints. The [order check](isolated/order.csv) found that one of 23 unexpected checked selections matched the opposite side and 22 fell outside both reference groups. Protecting old selections prevented displacement, but none of nine additional choices matched the expected side.

All methods withheld answers on all 121 exact day or week labels under [both rubric versions](results/calendar.csv), including the [follow-up](isolated/calendar.csv). This is a diagnostic of ingestion and the deterministic interval rule. No official BEAM score was computed.

## A date can belong to the wrong action

In BEAM 500K conversation 23, temporal question 1 mentions attendance first and registration second. The source groups put registration first. In user turn 167, the speaker reports being registered for a workshop on February 20. That supports a scheduled workshop. The day the speaker registered remains unknown. Turn 397 reports attending a different workshop on April 9. [Matched records 1697 and 1702](inspection.csv) illustrate both issues. We left the mappings and rubrics unchanged.

[Codex review](review.csv) of 20 checked occurrence proposals found support for each action and day in the masked text. Three subject pointers needed revision, including an individual substituted for a group. One promotion described the recipient rather than the person granting it. These are single-reviewer judgments on sampled proposals. They do not estimate precision on unseen conversations.

## Controlled examples and fictional reports

The [18 synthetic contrasts](results/controls.csv) included six observed actions. Unchecked Luna found all six and falsely promoted three other cases. Checked claims found three of six and falsely promoted zero. Separating a later clause with its own date recovered [all six with zero false promotions](isolated/controls.csv) on those same examples. That result needs a fresh test set.

[18 independent fictional reports](results/dispatch.csv) after excluding two relays. All methods made zero wrong assignments.

| Requirement | Correct at receipt | Correct after later evidence |
|---|---:|---:|
| Existing vehicle evidence | 8 | 13 |
| Also require a Luna occurrence | 7 | 11 |
| Also require a checked occurrence | 2 | 3 |
| Keep vehicle and activity evidence independent¹ | 8 | 13 |

The primary checked method withheld 16 at receipt, including nine ambiguous, one unknown and six without activity support. Later it withheld 15, including three ambiguous, one unknown, one conflict and ten without support. [Optional activity evidence](isolated/dispatch.csv) preserved the original assignments by construction. A report can identify a vehicle without describing an action or naming the driver.

## Next test

Separate each participant's role from the action and its object. Give a scheduled event, the decision to schedule it and its actual occurrence independent time fields. Test questions that change only one role while using the same participants and dates. Keep every proposed link traceable to its words. Require a correct role and event match before a new candidate can supply an answer.
