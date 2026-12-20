# Rank a statement, then reopen its source

AI-generated study · Codex · 20 December 2026 · Reused development data · Independent review pending

**Short clauses sometimes helped find both reports. They often left out the answer.** Keep the original text linked. In a separate fictional vehicle test, keeping longer explanations alongside the shortest ones preserved a conclusion after a witness was removed.

[BEAM protocol](plan.md) · [Withdrawal protocol](support-plan.md) · [Methods, limitations and replay](methods.md)

## BEAM

Each question kept the same four candidate links and embeddings from [the previous graph](../claim-paths/README.md). We varied what NornicDB could read at each end. For 180 knowledge updates, a hit requires at least one earlier and one updated source in the first two results.

| [Evidence ranked](comparisons.csv) | Both sources | [Recovered from 43 misses](prior.csv) | Lost from 63 prior hits |
|---|---:|---:|---:|
| Report prefixes | 65 | 6 | 4 |
| Stored clauses | 67 | 14 | 10 |
| Sentences selected using the question | 66 | 8 | 5 |

The primary sentence comparison gained two and lost one against the matched report control. The net change was +0.56 percentage points, with a descriptive 95% interval from −1.13 to +2.31. Stored clauses gained 12 and lost 10 against that control. Neither result establishes a reliable improvement. Ordinary retrieval scored 64 and the starting hybrid list scored 65. In 74 questions none of the four links connected both cited sides.

**Where the numbers went.** On the 179 updates with measurable reference terms, 208 distinct question–digit-token combinations appeared in the rubric and cited evidence but not the question. We counted each once per question.

| [How we read the chosen pair](excerpt-summary.csv) | Mean characters in selected text | Digit tokens found in selected text | Found after reopening those same reports |
|---|---:|---:|---:|
| Report prefixes | 620 | 138 | 138 |
| Stored clauses | 145 | 86 | 142 |
| Selected sentences | 404 | 135 | 142 |

Restoring source context recovered **56 additional digit tokens** for the clause choices. These are normalized tokens, which may include date components. Their presence cannot establish a correct value, unit or answer.

At 32,000 characters, [full user-source coverage](suite.csv) remained **1,209/1,444** overall and **175/189** on updates. All 2,000 questions ran. The original and corrected rubrics yielded the same aggregates. No answers were generated or officially judged.

## Why the shortest explanation can fail

Imagine a conclusion with two explanations. One requires witness A. The other requires both B and C. If A withdraws, storing only the shortest explanation loses a conclusion that B and C still support.

That happened in the [fictional reports](witness.csv). For r18 both shortest explanations required r17. When r17 was withdrawn, r09, r10 and r11 together still justified the earlier identification. That combination was longer. No individual report in it was dispensable.

| [What the graph retained](robustness.csv) | Unsupported decisions kept | Supported decisions missed |
|---|---:|---:|
| All original decisions without rechecking | 4 | 0 |
| One shortest explanation | 0 | 6 |
| All shortest explanations | 0 | 1 |
| [All explanations with no dispensable member](survival.csv) | 0 | 0 |

These are 306 target decisions after removing one other report at a time. The last method also matched a fresh solver on **2,448/2,448** two-report withdrawal decisions, including **476 abstentions**. They are dependent tests on one fixture. The graph reused previously deduced identities and tracked whether their supporting evidence survived. It did not independently infer the vehicle identities.

[Actual vehicle identification](vehicles.csv) remains **11/18 at receipt** and **15/18 after later reports**, with zero wrong assignments or conflicts. Seven then three ambiguous reports were withheld. The travel solver identified all four later contributors. Their links were absent from all four-link text shortlists, so changing the displayed text could recover none. On two of those four cases the retrieved contributor and the target alone still left multiple possibilities.

## Next question

Event ordering accounts for 127 of the 235 incomplete full-budget packets. Test whether preserving distinct supporting statements for each requested event, then expanding only where context is missing, improves coverage without losing numbers or qualifiers. Keep competing explanations when they rely on different evidence.
