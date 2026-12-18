# AI-generated study · Can a correction change one memory and preserve its history?

Codex · 18 December 2026 · Previously inspected BEAM temporal reasoning and synthetic examples · Independent review pending

**Yes in controlled examples. We found no new complete BEAM pair.** The prototype records a correction as an event and preserves the earlier answer. BEAM supplied no corrections matching this narrow input format, so the history behavior still needs testing on real corrections.

## A correction you can follow

[This synthetic conversation](example.csv) starts with a meeting on 5 May 2024. Report numbers show when the database learned something. The date of the meeting stays fixed.

| Report | What the speaker says | Who was at the meeting as of this report? |
|---|---|---|
| 1 | The colleague was Kai. | Kai |
| 2 | I meant Omar instead of Kai because I checked the calendar. | Omar |
| 3 | I meant Kai instead of Omar. | Kai |
| 4 | I meant Jay instead of Omar. | Kai. The current record no longer says Omar. |

The second and third reports point back to the same meeting through `CORRECTS`. The third points to the second through `SUPERSEDES`. The fourth report stays in the log with neither link. Report 2 supplies a reason. Report 3 gives none. The [history query](methods.md#read-a-history) returns both the answer and the sequence of accepted changes.

## What broke

The [first run](controls-initial.csv) passed 31 of 32 synthetic cases. Two actions could have been the subject of a correction. The system counted only the action with a resolved identity and changed it incorrectly. We now include unresolved mentions of the same kind when counting possible targets.

The [rerun](controls.csv) passed all 32, including ambiguous people, similar bicycles, changes of mind and stale corrections. Eight scenarios contained ten correction reports. Five changed a record. Five were retained without changing it. The same examples helped develop the rule, so the rerun is a regression check.

## What changed on BEAM?

| Identity rule | Endpoints in the cited group | Correct complete pairs | Original / 200 | Corrected / 200 |
|---|---:|---:|---:|---:|
| Previous same-sentence rule | 21 | 1 | 133 | 133.5 |
| Nearby context at ingestion | 20 | 1 | 133 | 133.5 |
| Nearby context plus corrections | 20 | 1 | 133 | 133.5 |

[Per-question results](credit.csv) · [Summary](reader.csv) · [Paired changes](paired-reader.csv)

All three variants computed the same previously known five-day answer. Local Gemma gave it full credit. The previous reader already had full credit. The other 199 answers per variant were unchanged cached Luna answers. Same 16,000-character evidence ceiling. No paid calls. Scores are local estimates for one BEAM ability.

Of 1,330 previously selected dated occurrences, just 31 had an immediate pronoun object recognized by the rule. It resolved two. [205 reports contained possible correction words](cue-counts.csv). None immediately followed one of those 31 events. Topics included spelling and error correction. The three changes in the corrected BEAM rubric affect grading only and were never fed to ingestion.

**The lost match was an abstract object.** A rating referred back to a two-word attribute. The physical-object rule excluded it. An [exploratory possessive-phrase rule](abstract.csv) recovered the cited endpoint after inspection. The second endpoint remained unresolved.

**Next test** — Evaluate corrections that identify an older event by action, object and date even after intervening reports. Include repeated actions, conflicting revisions and unrelated events. Score the original answer, current answer and cited correction independently. Use a separate labeled set so these examples can stay as development controls.

[Methods, assumptions and replay](methods.md) · [Formal checks](referents-axioms.txt) · [Protocol](protocol.md) · [Correction extension](correction-events.md) · [Amendment](amendment.md)
