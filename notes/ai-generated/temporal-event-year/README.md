# AI-generated study · Can another report supply a missing year?

Codex · 19 December 2026 · Development data reused · Independent review pending

**No second report met the identity rule.** Qwen's original checked result stayed at 3 right, 2 wrong and 145 withheld. Corrected v1 stayed at 4 right, 1 wrong and 145 withheld. Assuming a shared year recovered two answers but introduced three errors. Both predictions failed. Keep the original year requirement for verified answers.

## Where the year went missing

Qwen chose one assertion per endpoint or abstained. In the [recursive search](../temporal-event-requery/README.md), 120 selections had a month and day without a year. Of those, 103 had another report with a complete date in view. Only eight had the same month and day, four had a compatible role with no caution flag, and none repeated the same date-stripped assertion. Even searching the whole conversation after scoring increased those last three counts only to 13, five and zero.

The [previous 24 rejected pairs](../temporal-event-requery/README.md) with missing years contained **36 incomplete endpoints**. Only one had a matching month, day and eligible role elsewhere in view. After checking the partial assertions themselves, ten carried a caution flag or repeat cue and nine missed the target role. Seventeen remained eligible for conditional arithmetic. A paraphrase can describe the same event without passing the wording check.

[Opportunities](opportunities.csv) · [Endpoint decisions](endpoints.csv) · [Full-graph diagnostic](pairs/full-graph.csv)

## When the same year is an assumption

April 30 to May 4 takes four days within one year. February 28 to March 1 can take one or two. We withheld when possible calendars disagreed. Even an unambiguous distance under this condition cannot establish that the events really happened in the same year.

| Recursive view, 150 numeric labels | Original right / wrong / withheld | Corrected v1 right / wrong / withheld |
| --- | ---: | ---: |
| Qwen, explicit year required | 3 / 2 / 145 | 4 / 1 / 145 |
| Qwen, same year assumed when missing | 5 / 5 / 140 | 6 / 4 / 140 |
| First-ranked, explicit year required | 4 / 4 / 142 | 5 / 3 / 142 |
| First-ranked, same year assumed when missing | 10 / 4 / 136 | 11 / 3 / 136 |

Both additional correct Qwen answers matched the cited sources and dates. All three new errors missed that check. The paired 95% interval for the change in correct answers was 0 to +3.38 percentage points. The first-ranked control gained six correct and zero wrong (+1.32 to +7.38 points). In the earlier date-preserving view it gained seven correct and zero wrong. Both views reuse the same conversations.

[Scores including 121 narrow labels](scores.csv) · [Changes](changed.csv) · [Source checks](matches.csv)

## What if we skip ineligible options?

The [follow-up](selection-plan.md) tried every pair in the existing lists of up to six options per side. On original BEAM the first eligible pair with explicit years gave **8 right and 22 wrong**, up four right and 18 wrong. Requiring all eligible pairs to agree gave 4 right and 10 wrong. Agreement among the surviving options can still select the wrong event. Reject this change.

| Matching pairs somewhere in the recursive lists | Questions / 195 |
| --- | ---: |
| Both cited sources and compatible dates | 92 |
| One date per statement | 76 |
| Single dates and no caution flags | 38 |
| Single dates and matching temporal roles | 41 |
| Single dates passing both checks | 18 |
| Both checks and explicit years | 8 |

The 38 and 41 are parallel checks. These are source diagnostics, with reference IDs used only after selection. Reference compatibility allows an unknown year. Matching the cited message does not establish that we selected the right action.

[Losses](pairs/stages.csv) · [Eligible sources](pairs/available.csv) · [Results on both rubrics](pairs/scores.csv)

## Fictional police reports

Of 20 reports, two were relays. On 18 direct reports, explicit AM/PM or relative times gave six correct minutes at both cutoffs. Assuming the report referred to the preceding 12 hours gave 15 right, zero wrong and three withheld. This fixture uses a shared local dispatch clock. The assumption could fail for a delayed report.

| Cutoff | Right vehicle | Ambiguous | Unknown | Vehicle withheld | Right vehicle and time, explicit → bounded |
| --- | ---: | ---: | ---: | ---: | ---: |
| At receipt | 6 | 10 | 2 | 12 | 2 → 5 |
| After later evidence | 11 | 5 | 2 | 7 | 4 → 9 |

No wrong vehicle matches, conflicts or wrong joint answers. The [movement replay](movement.csv) retained four of four maneuvers, zero false positives and 16 withheld at both cutoffs. Time inference did not change vehicle selection.

[Clock results](clocks.csv) · [Individual reports](police.csv) · [Methods, proof limits and replay](methods.md)

## Next test

Check the scope of a qualification or temporal role inside each statement. In “I finished on Friday before the deadline,” the deadline describes a constraint. It need not disqualify the completion. Test whether binding each phrase to its own action preserves more of the 76 matching pairs without admitting false events. Keep year assumptions separate.
