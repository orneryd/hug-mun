# AI-generated study · What does a date actually qualify?

Codex · 19 December 2026 · Reused development data · Independent review pending

**Keep the original verification rule.** Attaching uncertainty and roles to individual dates left checked Qwen answers unchanged. Reading a date literally recovered useful clues, but several were attached to the wrong event. This diagnostic uses temporal questions only. The [full-suite grade](../beam-m3/README.md) is unchanged.

## Did smaller scopes help?

In “I finished testing on February 1 before the deadline of February 8,” the new parser represents completion and deadline separately. We projected 16,068 date mentions from 15,536 statements across 100 conversations. NornicDB returned their source offsets, roles and caution flags. We reused both 16,000-character evidence views and the frozen example-free selections.

| Recursive view | Compatible pairs somewhere in the lists / 195 | With explicit years | Among Qwen selections |
| --- | ---: | ---: | ---: |
| Previous | 18 | 8 | 6 |
| Local caution and bound handling | 15 | 7 | 6 |
| Local roles only | 16 | 7 | 6 |
| Both | 15 | 7 | 6 |
| Both, allowing one eligible date among several | 16 | 7 | 7 |

The final rule gained one source pair and lost three, paired 95% interval −3.08 to +1.02 percentage points. It improved the pair count among Qwen selections by one, but that pair lacked a full date. Checked answers stayed at 3 correct and 2 wrong on the 150 original numeric questions and 4 correct and 1 wrong on corrected v1. Both withheld 145. Both [primary and secondary predictions](plan.md) failed.

[Source checks](sources.csv) · [Scores and intervals](scores.csv) · [Changes](changes.csv) · [Methods and replay](methods.md)

## What if we return a date as a citation?

The [follow-up](mention-plan.md) kept one literal date per selected statement, including questions, plans and uncertain reports. It computed their distance in a separate graph projection. This measures the numbers obtainable from mentions. It cannot establish occurrence.

| Recursive Qwen, 150 labels | Original right / wrong / withheld | Corrected v1 right / wrong / withheld |
| --- | ---: | ---: |
| Original checked rule | 3 / 2 / 145 | 4 / 1 / 145 |
| Literal dates with years | 9 / 8 / 133 | 11 / 6 / 133 |
| Local checks with a shared year assumed if missing | 6 / 4 / 140 | 7 / 3 / 140 |
| Literal dates with that assumption | 27 / 20 / 103 | 29 / 18 / 103 |

Explicit years yielded six extra correct answers and six extra errors on original BEAM. The prediction of more gains than errors failed there. The change in correct answers alone had a paired interval of +0.68 to +8.06 points. Of these six gains, five matched both cited sources and dates. Only one of the six new errors did. Five gains and five errors involved a different date role than requested. A simple role override cannot reliably separate the groups.

The number of compatible pairs present somewhere in the lists rose from 18 to 76 when checking mentions alone. Just 28 had years on both sides. Qwen selected 31 compatible pairs, 11 with both years. Scoring references were introduced after selection. They cannot serve as a live decision rule.

[Numeric comparison](mentions/scores.csv) · [Evidence counts](mentions/sources.csv) · [Overlapping flags](mentions/attributes.csv) · [Per-question changes](mentions/changes.csv)

## Fictional police reports

Times below assume observations within the previous 12 hours. Every policy saw 18 direct reports and two excluded relays at each cutoff. The broader whole-report caution list is a new ablation. The local rule ties the [previous clock result](../temporal-event-year/clocks.csv).

| Treatment | Correct time | Wrong | Withheld | Correct vehicle and time at receipt → final |
| --- | ---: | ---: | ---: | ---: |
| Caution anywhere in the report | 11 | 0 | 7 | 5 → 9 |
| Caution in the clock sentence | 15 | 0 | 3 | 5 → 9 |
| Literal clock reading | 16 | 1 | 1 | 5 → 10 |

All 17 literal readings matched the reported minute. In [r05](../temporal-agreement/reports.csv), the witness said around 9:06. The [fixture](../temporal-agreement/routes-key.csv) puts the sighting at 9:05. The literal reading created one wrong joint answer at both cutoffs. No clock conflicts. Without the 12-hour assumption, the three policies supplied five, six and six correct times respectively with no errors.

Vehicle identities stayed at 6 correct, 10 ambiguous and 2 unknown at receipt, then 11 correct, 5 ambiguous and 2 unknown later. No wrong assignments or conflicts. Withheld counts were 12 and 7. Four of four maneuvers survived with zero false positives and 16 withheld. The fixture cannot establish real-world accuracy.

[Clock readings and occurrence times](mentions/clock-sources.csv) · [Local results](local/clocks.csv) · [Movement](local/movement.csv)

## Next test

Return two separate fields for the date a source mentions and what the source establishes. Test whether an independent match on actor, action and object separates the additional correct pairs from errors. Measure the tradeoff without giving the selector reference IDs or answers.
