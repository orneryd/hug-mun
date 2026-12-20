# AI-generated study · Does searching again complete the timeline?

Codex · 19 December 2026 · Reused conversations · Independent review pending

**A second search found 128 more cited groups but left two fewer timelines complete.** Qwen gave the same checked answers on both BEAM rubrics as the [date-preserving baseline](../temporal-event-spans/README.md). Keep that baseline. These are retrieval diagnostics and a duration test. The [full-suite grade](../beam-m3/README.md) stays unchanged.

## Which evidence survived?

We kept original source pointers, the first hybrid hits and their visible dated statements. We changed how the remaining candidate slots were filled. Every view had a 16,000-character ceiling.

| Search | Cited groups / 2,745 | Complete sets / 200 | Both dates / 195 | Every cited turn / 1,444 |
| --- | ---: | ---: | ---: | ---: |
| Original hybrid | 444 | 4 | 110 | 790 |
| Dates protected | 1,142 | 43 | 116 | 1,090 |
| Shared terms | 1,256 | 41 | 116 | 1,078 |
| Nearby reports | 1,152 | 41 | 116 | 1,129 |
| Similar vectors | 1,146 | 43 | 115 | 1,083 |
| Combined, two rounds | 1,270 | 41 | 115 | 1,125 |

The [primary prediction](plan.md) failed. Three ordering questions gained complete sets and five lost them. Three losses happened during search and two when fitting statements into the window. The paired 95% interval for the change in completeness spans −4.0 to +1.5 percentage points. Only 55 of 200 had every group available before packing, down from 57.

Mean coverage per ordering question rose from 53.23% to 55.44% (paired interval +0.17 to +4.24 points). Across 1,444 questions with uniquely identifiable user citations, 73 gained and 38 lost a statement from every cited turn (+0.91 to +4.00 points). A statement from the right message can still omit the detail. Among 108 positionally aligned ordering questions, groups sharing a word with the rubric fell from 357 to 354 of 783.

[All abilities](suite.csv) · [Ordering](summary.csv) · [Paired changes](paired.csv) · [Where losses occurred](loss-totals.csv) · [Per question](losses.csv)

## Where Qwen lost the dates

Qwen chose one assertion or abstained separately for each endpoint, without examples. The graph checked the dates and elapsed days. The two searches supplied compatible sources and dates on 116 and 115 questions respectively. Both endpoints survived the six-option lists on 93 and 92, Qwen chose both on 39 and 38, and **four matched pairs passed verification in either arm**. These counts use 195 mappable questions. The numeric test below uses different eligibility rules.

| Checked Qwen answer, either search | Correct | Wrong | Withheld |
| --- | ---: | ---: | ---: |
| Original BEAM | 3 | 2 | 145 |
| Corrected v1 | 4 | 1 | 145 |
| Original, narrower labels | 2 | 2 | 117 |
| Corrected v1, narrower labels | 3 | 1 | 117 |

**Why did 34 compatible pairs fail?** A post hoc join of [hits](answer-hits.csv) and [decisions](answer-decisions.csv) on question and arm found 24 with a missing year, nine flagged uncertain, seven with multiple dates and six with role mismatch. Counts overlap across endpoints. Select recursive Qwen hits with qwen_checked = 0 and count a reason once per question. The [compatibility check](../../../scripts/ledger-first/attach_score.py) allows a missing year when month and day agree. The [answer check](../../../scripts/ledger-first/choice_gate.py) requires the year and tests it before uncertainty and role. Supplying a year might expose further problems.

The [two-window sensitivity check](reconciled.csv) also tied. Picking the first option deterministically gave one more correct answer than Qwen in each expanded comparison, with one more error at baseline and two more after feedback. No evidence of an answer gain here.

[Endpoint losses](answer-retrieval.csv) · [Numeric results](answer-scores.csv) · [Paired changes](answer-pairs.csv) · [Frozen choices](reader.csv)

## Fictional police reports

All 20 reports fit at both cutoffs. The previous movement choices still yielded four of four maneuvers, zero false positives and 16 withheld, including two relays. An exploratory filter checked explicit character positions against the existing route candidates for 18 direct reports.

| Cutoff | Correct before → after | Wrong | Ambiguous after | Unknown | Conflicts | Withheld after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| At receipt | 5 → 6 | 0 | 10 | 2 | 0 | 12 |
| After later reports | 10 → 11 | 0 | 5 | 2 | 0 | 7 |

Only r09 improved. Its second and last characters reduced three possible vehicles to one. Both clues occur together, so this gain cannot establish that joining separate statements helped. A tentative reading in r08 stayed provisional. The true vehicle remained available for 16 of 18 reports at both times. A filter cannot recover the two missing candidates.

[Report decisions](fragments.csv) · [Totals](fragment-scores.csv) · [Methods, sources and proof limits](methods.md)

## Next test

First test whether another statement about the same occurrence explicitly establishes a missing year. Withhold when the evidence conflicts. Keep original candidates available. Replace repeated evidence only when a new statement contributes a missing event or date. Count lost complete sets and wrong answers alongside gains. Test endpoint selection separately with a fixed candidate list.
