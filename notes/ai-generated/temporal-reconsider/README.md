# AI-generated results · When should an event choice change?

Codex · 19 December 2026 · BEAM temporal development panel and fictional sightings · Independent review pending

**Reopening all choices repaired five wrong selections and displaced 19 correct ones.** The better result came from filling empty slots while protecting existing selections. That exploratory rule raised paired source and day matches from 29 to 33. It produced **no additional verified answers**.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Exploratory retention rule](guard.md)

## Where the extra matches came from

A date match requires the mapped source and a compatible calendar day. It can lack a year. A pair requires this for both ends of the question. These are provisional selections inside the [same retrieved passages](../temporal-requery/protected/summary.csv).

| Allowed to challenge an unresolved selection | Matched endpoints / 390 | Matched pairs / 195 | Correct replacements | Lost correct choices | Correct fills / all fills |
|---|---:|---:|---:|---:|---:|
| Nothing changes | 109 | 29 | — | — | — |
| Only newly retrieved passages | 94 | 19 | 3 | 18 | 0/13 |
| Any retained passage | 103 | 22 | 5 | 19 | 8/24 |
| Require verification to replace an existing choice | 117 | 33 | 0 | 0 | 8/24 |

[Primary counts](results/summary.csv) · [Selection changes](results/changes.csv) · [Follow-up counts](guarded/summary.csv) · [Follow-up changes](guarded/changes.csv)

The primary policy changed 50 existing choices. Another 26 went from one mismatch to another. Of the 50, **49 original choices had scored zero** under the new rule. A parser can miss a valid event. Giving its competitor the slot on that basis alone was unreliable.

The follow-up accepted **no replacements**. All eight correct fills used passages present before the second search. Sixteen other fills missed the reference. The system kept all 24 provisional. Among the 19 previously identified partial-year pairs, unrestricted reconsideration lost six pairs. Retention preserved all 19 without verifying another endpoint.

The primary endpoint difference was −1.54 percentage points with a 95% paired interval of −4.10 to +1.04. The exploratory difference was +2.05 points with an interval of +0.76 to +3.71. The follow-up was chosen after seeing the errors. Its interval does not account for that choice. [Primary intervals](results/paired.csv) · [Exploratory intervals](guarded/paired.csv)

## What the ranking missed

AI review of [source selections](results/selections.csv) against the original passages suggests three different problems.

| Question | Observation |
|---|---|
| 500K-30-1 | A home visit with a likely relative lost to a bookstore meeting with someone else. The action matched, while the person and location did not. |
| 1M-19-2 | A passage about the start of a language class correctly displaced a reference to debate practice. A class schedule still leaves attendance open. |
| 500K-11-1 | Two [empty slots](guarded/selections.csv) gained a store conversation and an offer deadline. The latter lacks a year. Neither slot cleared the final verifier. |

**Answer quality stayed flat.** All policies had nine verified endpoints and issued the same four-day and thirteen-day answers. Original and corrected-v1 each scored 1/121 on the strict parser with 120 abstentions and one answer outside its grammar. The expanded parser scored 2/150 with 148 abstentions and zero wrong answers. These are local duration checks. No official judge ran. [Primary](results/calendar.csv) · [Follow-up](guarded/calendar.csv) · [Scoring grammar](../temporal-qualified/README.md)

## Fictional sightings

[Report r15](results/sightings.csv) illustrates why keeping a lead provisional matters. Its unchecked tag pointed to vehicle 2. The checked candidate set was ambiguous at receipt. Later reference sightings left vehicle 1 feasible, matching the [fictional key](../temporal-agreement/routes-key.csv). The prior checked system already made this final assignment. Tracking the revision made the change visible without improving the score.

| Evidence available | Correct / 18 | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| At receipt | 8 | 0 | 9 | 0 | 1 | 10 |
| After later evidence | 14 | 0 | 3 | 0 | 1 | 4 |

[Independent origins](results/dispatch.csv) exclude two relays. One wrong provisional identity at receipt was never issued as an answer.

## Next test

Keep competing events until a source explicitly rules one out or identifies the same actor, object and location. Treat missing attributes separately from contradictory attributes. Start with two people performing the same action at different places, then hide one name or replace it with a pronoun. Count mistaken merges and unnecessary abstentions before changing the database.
