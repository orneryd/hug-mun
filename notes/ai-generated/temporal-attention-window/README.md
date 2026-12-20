# AI-generated study · Does doubling context recover both events?

Codex · 19 December 2026 · Exploratory BEAM replay · Independent review pending

**Keep 16k for the next iteration.** When we filled both budgets, the new joint selector found 61 complete pairs at 16k and 62 at 32k. It gained three and lost two. The larger gain came from retaining the original question alongside Luna's interpretation. These are retrieval matches on reused data. The full-suite score is unchanged.

A pair means the selected passages match both annotated sources and compatible calendar days. The benchmark supplies 200 temporal questions. Five lack mapped reference pairs. Missing years can still match. A claim needs further checks before we can use it to answer.

## Where context helped

| Character / turn limits | Mean characters | Both in window | Both in native five | Native first | Attention | Local | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16k / 24 | 6,506 | 126 | 71 | 21 | 21 | 43 | 60 |
| 32k / 24 | 6,759 | 126 | 71 | 21 | 21 | 44 | 61 |
| 16k / 48 | 9,180 | 126 | 65 | 18 | 20 | 45 | 60 |
| 32k / 48 | 10,043 | 126 | 65 | 18 | 20 | 46 | 60 |
| Deep 16k | 15,975 | 127 | 53 | 20 | 20 | 46 | 61 |
| Deep 32k | 31,839 | 127 | 57 | 17 | 20 | 49 | 62 |

All counts are out of 195. A column can only be compared against the same stage. The first two evidence columns are retrospective upper bounds. Local and joint search the full extracted window. Native and attention choose from five per endpoint. [Window sizes](results/sizes.csv) · [Rankings](results/scores.csv) · [Joint choices](results/joint-scores.csv) · [Paired budget comparisons](results/joint-depth.csv)

The primary hypothesis failed. At 24 turns the larger cap added one date mention across all questions and changed zero top-five pair outcomes. Deep retrieval added 4,457 date candidates over deep 16k without increasing the total pairs available. The joint gain of one pair has a 95% conversation bootstrap interval of −1.55 to +2.60 percentage points.

## Why the selector improved

1. **Look near the date.** At 32k / 48, ranking within the five by nearby words recovered 34 pairs versus 18 with fusion. Opening selection to every extracted date recovered 46. This uses more candidates. Compared with flat word matching across all dates, proximity alone gained seven net pairs, with an interval spanning zero. [Paired comparisons](results/paired.csv)
2. **Keep the question.** At deep 32k, the local score got 49 pairs. Adding terms from the original question got 61. Requiring distinct mentions alone got 50. Combining both got 62, gaining 13 and losing zero against local (+6.67 points, exploratory 95% interval +3.11 to +10.61). Single event matches fell from 196 to 194 when enforcing distinctness on the combined terms. One mention may legitimately describe both endpoints. [Pair outcomes](results/pair-hits.csv) · [Intervals](results/joint-paired.csv)
3. **Separate context from word weights.** The local score gained four and lost one between the deep runs. [All five changes](results/changes.csv) involved evidence already present at 16k. Using 32k word frequencies on the 16k pool reproduced the 49 count. The reverse got 46. Extra passages changed what looked distinctive. The [crossed weights](results/joint-scores.csv) are diagnostic only.
4. **Avoid assuming two dates share an event.** At deep 32k, 44 endpoints had matching and competing time roles in the pool. The reserve rule found no qualifying same-key swap. This leaves the rule untested on real eligible swaps. The available roles and keys are machine estimates.

## Why 62 pairs do not mean 62 answers

Only 18 of the 62 matched pairs had explicit years on both sides. An exploratory calculation that trusted any two complete selected dates returned 19 correct and 32 wrong durations on 150 original day/week checks, withholding 99. Corrected-v1 gave 20 correct and 31 wrong. These are numerical matches even if the selected event was wrong. The [existing verifier](results/duration.csv) still gave 2 correct, 0 wrong and 148 withheld in both views. No automatic promotion or fresh generation occurred.

The [fictional movement replay](results/movement.csv) retained four explicit movements, zero false positives and 16 abstentions at both cutoffs. All 20 reports already fit. [Vehicle resolution](results/vehicles.csv) excluded two relays. Correct assignments rose from 5 at receipt to 10 at final review. Ambiguities fell from 11 to 6, unknowns stayed at 2 and abstentions fell from 13 to 8. No conflicts or incorrect assignments. The joint two-event rule has no equivalent task on these single reports.

**Next experiment.** For the 44 matched pairs missing a year, find a second mention of that same action and participant in the timeline. Test whether it supplies a year without contradicting the first report. Require an independent source for promotion. Measure wrong durations and abstentions on fresh examples before changing the gate. Preserve the original selector as a control.

[Plans and reproducibility](methods.md)
