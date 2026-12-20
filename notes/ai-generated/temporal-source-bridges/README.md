# AI-generated study · Does searching again from a source help?

Codex · 20 December 2026 · Development data · Independent review pending

**No measurable gain from the extra search.** On 16 additional ordering questions, the original linked search averaged 38.50% on normalized ordering. Searching again from a source averaged 38.32%. The 95% paired interval for the change runs from −4.47 to +4.54 percentage points. These are local Qwen answers and Gemma judgments. The [historical full-suite score](../beam-m3/README.md) stays separate.

| Search | Mean ordering, additional 16 | Mean recall, additional 16 | Earlier 8, ordering |
| --- | ---: | ---: | ---: |
| Combined terms | 36.97% | 39.55% | 27.28% |
| Linked actions | 38.50% | 39.82% | 34.93% |
| Linked actions plus source terms | 38.32% | 37.63% | 34.16% |

The [earlier gain](../temporal-action-dials/README.md) shrank from 7.65 to 1.53 points. Linked actions won six, tied four and lost six against combined terms on the additional questions. The interval spans −3.24 to +6.00 points. All 24 together gave +3.57 points (−0.58 to +7.59). The original and corrected ordering rubrics are identical.

[Plan](plan.md) · [Question results](grades.csv) · [Paired estimates](reader-deltas.csv) · [Methods](methods.md)

## Did the right events reach the answer?

On the 16 additional questions, switching from combined to linked gained 16 expected items and lost 16. Searching again gained 14 and lost 19. Among 35 item pairs common to both initial answers within their questions, inversions fell from 16 to 12. After searching again, a different set of 26 common pairs had eight inversions before and eleven after.

For linked actions, Gemma recognized 24 of 48 expected events with a strong wording match in a cited excerpt. It also recognized 24 of 70 without that match. The test can miss paraphrases and reward the wrong action. These are diagnostics on the same development sample.

[Diagnostic plan](diagnostic.md) · [Per-item trace](item-trace.csv) · [Common pairs](matched.csv) · [Evidence breakdown](stages.csv)

## Retrieval across both BEAM versions

Both linked and extra search retained all mapped citations for 1,160 of 1,444 eligible questions out of 2,000. Across 200 ordering questions, strict word support fell from 583 to 575 of 1,536 items. The mean within-question change was −0.28 points (−1.44 to +0.89). Unrelated controls rose from 25 to 28. Allowing looser matches gave 568 and spending excerpt space on new terms gave 554. Of [165 difficult items](misses.csv), two were gained and three lost, leaving three supported.

[All categories](suite.csv) · [Item totals](order-total.csv) · [Uncertainty](changes.csv) · [Routing](routing.csv)

## Fictional reports

Among 18 firsthand targets, searching again produced 9 correct links, 4 wrong and 5 withheld at receipt. At final review the counts were 10, 7 and 1. Requiring agreement across feasible histories before ranking gave 9, 0 and 9 then 14, 0 and 4. Including every unanimous graph candidate restored 10, 0 and 8 then 15, 0 and 3, equal to graph-only. Fifteen targets had an available counterpart at receipt and 18 at final review. Vehicle identity remained ambiguous for seven then three, with zero conflicts. No real records.

[Results](reports.csv) · [Graph comparison](graph/reports.csv) · [Next experiment](../temporal-single-event/plan.md)
