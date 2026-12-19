# AI-generated results · Can we answer a deadline question without claiming the work happened?

Codex · 19 December 2026 · Exposed BEAM temporal questions and fictional reports · Independent review pending

**Yes, for one previously identified question.** The revised verifier answered four days on both rubrics. It withheld the other 120 exact-duration answers. Removing the motivating example leaves zero answers. This demonstrates a specific capability and gives no independent evidence of a general improvement.

[Study plan](protocol.md) · [Methods, code and replay](methods.md) · [Exact results](results/calendar.csv) · [Post-score diagnostic](audit-plan.md)

## What changed?

In BEAM 100K conversation 03, question 1, turn 13 gives the first sprint deadline as April 1, 2024. Turn 53 describes a new sprint deadline of April 5 in connection with accessibility improvements. Hug-Mun linked the dates based on the shared topic, revision language and one compatible earlier deadline in the available passages. The speaker did not explicitly repeat the sprint number. That identity link remains an inference.

```text
Turn 13                              Turn 53
First sprint                         Updated sprint
    │ DUE_BY                              │ DUE_BY
    ▼                                     ▼
April 1, 2024  ◀──── SUPERSEDES ──── April 5, 2024

                 Four days later
             Completion date unknown
```

The question asks about a change in a constraint. Our previous completion check could never answer it. [Both source groups and both dates matched](results/issued.csv).

| Verifier | Usable endpoints / 390 | Pairs ready / 195 | Correct / 121 | Wrong | Withheld |
|---|---:|---:|---:|---:|---:|
| Previous occurrence rule | 2 | 0 | 0 | 0 | 121 |
| Allow explicitly typed constraints | 5 | 1 | 0 | 0 | 121 |
| Also follow the revision link | 5 | 1 | 1 | 0 | 120 |

[Endpoint counts](results/summary.csv) · [Original and corrected-v1](results/calendar.csv) · [Paired uncertainty](results/paired.csv). Both views use the same predictions. The independent arm deliberately withholds revision comparisons without a link. This comparison does not establish that an edge is necessary to subtract dates. It tests a policy requiring evidence of replacement. The paired 95% interval for the increase in source-supported exact agreement includes zero, from 0 to 2.54 percentage points. No official BEAM score was computed.

## Why only one answer?

Retrieval was fixed at 200 questions, up to 24 user turns and 16,000 characters each. Of 195 questions with paired source groups, 32 had both expected passages selected. For [29 pairs with compatible days](results/pairs.csv), the overlapping checks found the following.

| Check | Passed / 29 |
|---|---:|
| Both requested relationships classified | 22 |
| Question routed to one scalar gap | 20 |
| Both source dates specify the year | 10 |
| Both selected relationships supported | 1 |

Nineteen pairs lack at least one year. Nine others have both years and still fail to establish both relationships. [Role breakdown](results/roles.csv) covers all 400 question sides, including incomplete requests. The study supplied no new context, model calls or inferred years.

## Counterexamples

The [first run](results/examples.csv) passed 14 of 16 [constructed cases](examples.csv). It treated a requested deadline move as established and missed a revision moving an essay deadline earlier. The [follow-up](revision.md) filters pending requests and distinguishes original from revised records. It passed [16 of 16](amended/examples.csv) on those same examples. These cases use hand-supplied slots and spans. They were reused during repair.

The fix removed one scheduled launch from two contexts because the launch was pending checks. Compare [initial claims](results/claims.csv) and [revised claims](amended/claims.csv), 500K-01 turn 605. All issued answers and rubric scores stayed unchanged. A conditional schedule deserves a separate representation. A confirmed launch date and a date conditional on testing answer different questions.

## Fictional reports

A report can establish when a witness says something occurred and when the report arrived. [Delay checks](results/lag.csv) used 18 independent origins at each cut, excluding two relays. We computed 17 delays that agreed with the stated clocks and withheld one missing observation time. Compared with the fictional underlying timeline, 16 were exact and 17 were within one minute. Later evidence did not change those delays.

[Vehicle control](results/dispatch.csv) reproduced the earlier route test. At receipt, observation time yielded eight correct, nine ambiguous and one unknown. Later it yielded 14 correct, three ambiguous and one unknown. Substituting receipt time yielded seven correct and 11 ambiguous at receipt, then 13 correct, two ambiguous and three conflicts. Neither clock produced a wrong vehicle assignment. This reuses the same fictional scenario.

## Next experiment

Start with the nine pairs that already have both years. Audit which action each date describes before adding year inference. For incomplete dates, retain the partial day and test whether an independent statement identifies the same event and supplies its year. Keep conditional schedules available for questions about plans. Never use report time as an automatic event year.
