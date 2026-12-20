# AI-generated results · Can two reports resolve a shared identity?

Codex · 19 December 2026 · Exposed temporal panel and fictional sightings · Independent review pending

**One additional fictional sighting was resolved correctly. A shifted landmark produced a wrong match with the same rule.** The BEAM run exposed an earlier obstacle. None of the 17 ambiguous positions had the required time relationship, so the new rule had no opportunity to improve an answer.

[Plan](protocol.md) · [Methods and replay](methods.md) · [Lean rules](../../../evidence/identity/OriginIntersection.lean)

## Why the link matters

In [r01 and r05](../temporal-agreement/reports.csv), two sources described a vehicle drifting or weaving near the same place at overlapping times. They disagreed about color. The first report allowed vehicles 1 and 2. The second allowed only vehicle 1. Intersecting those possibilities after both reports arrived resolved r01 correctly. Making a color disagreement an automatic veto lost the gain.

In the [shifted version](results/intersections.csv), r01 named Junction. A different report there described a vehicle with the same two initial plate characters. Both cars could have that prefix. Combining the reports incorrectly selected vehicle 2. Independent witnesses can still be describing different things.

## Fictional results

18 distinct origins, two relays excluded. Each count shows receipt → final evidence. Withheld includes ambiguous, conflicting and unknown outcomes.

| Link requirement | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Prior range policy | 5 → 9 | 0 → 0 | 11 → 7 | 0 → 0 | 2 → 2 | 13 → 9 |
| Same landmark and overlapping time | 6 → 11 | 2 → 3 | 8 → 2 | 0 → 0 | 2 → 2 | 10 → 4 |
| Also require shared detail | 5 → 10 | 0 → 0 | 11 → 6 | 0 → 0 | 2 → 2 | 13 → 8 |
| Also reject conflicting colors | 5 → 9 | 0 → 0 | 11 → 7 | 0 → 0 | 2 → 2 | 13 → 9 |

The loose rule mixed vehicles for five final reports and issued three wrong answers. The shared detail rule linked only one pair in the original fixture. The [earlier checked control](../temporal-qualifier-scope/results/dispatch.csv) remains stronger at 14/18 final. [All counts](results/routes-summary.csv)

For the [16 location variants](../temporal-precision/stress.md) every policy had one correct, 15 ambiguous and 15 withheld at receipt. At final availability the prior and color policies had four correct and 12 ambiguous. Both other policies had four correct, one wrong and 11 ambiguous. Each withheld every ambiguous case. The three clock variants gave two correct and one ambiguous at receipt and three correct later for every policy. No variant produced a conflict or unknown. The variants reuse six location reports and two clock reports.

## BEAM

Each method replayed the same 200 questions with the same passages, up to 24 turns and 16,000 characters each. Of 390 mapped endpoints, 17 had multiple identity candidates. **Zero passed the check for an eligible source relationship in the requested role.** Neither a different turn, different wording nor explicit independent attribution got to narrow the dates. This experiment cannot distinguish the three methods on BEAM.

All methods retained nine verified dates and two complete pairs. For original and corrected-v1 the strict local calculation returned 1/121 correct with 120 withheld and one answer outside the grammar. Expanded scoring gave 2/150 correct with 148 withheld. Neither counted a wrong numeric answer. These are local temporal checks. The latest full-suite measures are in the [five-run comparison](../beam-m3/README.md).

[Gate counts](results/beam-origins.csv) · [All positions](results/origins.csv) · [Verified outcomes](results/summary.csv) · [Duration scores](results/calendar.csv)

## Corrections

In a [constructed history](results/histories.csv) the candidate sets were {1, 2, 3}, {2, 3, 4} and {1, 2, 4}. Only 2 appeared in all three. Withdrawing the third report reopened the choice between 2 and 3. A separate example kept the conclusion because independent support survived. The 19 checks use supplied provenance and revision links. They test how to reason over typed records. Automatic extraction of those links remains open.

## Exploratory follow-up

We [looked earlier](early-plan.md) in the same contexts. Fourteen of the 17 ambiguous endpoints had another candidate in a different turn. Thirteen had a related mention. Seven had a proposal for the requested time relationship. Only one had a grounded relationship in the other turn, and it failed the date compatibility test. Four had compatible days, a separate overlapping count. The parser found no independent source among the related mentions. [All 17 cases](early/leads.csv)

We also checked whether the shared characters in a partial plate distinguish one of the three registered vehicles. The behavior rule stayed available. This prevented the known wrong assignment for the shifted landmark. It retained the correct match for the original sighting. We designed the change after seeing the failure. It needs new cases with unseen vehicles and misleading independent observations.

| Follow-up at receipt → final | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Original 18 | 5 → 10 | 0 → 0 | 11 → 6 | 0 → 0 | 2 → 2 | 13 → 8 |
| 16 location variants | 1 → 4 | 0 → 0 | 15 → 12 | 0 → 0 | 0 → 0 | 15 → 12 |
| 3 clock variants | 2 → 3 | 0 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 1 → 0 |

[Case records](early/distinct.csv) · [Counts](early/distinct-summary.csv). All BEAM predictions remained unchanged.

## Next test

Distinguish a later clarification by the same narrator from independent corroboration. Test whether a speaker can add an event detail, revise a date or resolve a pronoun without becoming a second witness. Include two similar events and later contradictions. Measure incorrect joins alongside successful ones.
