# AI-generated study · Can Qwen choose a single source for each event?

Codex · 20 December 2026 · Reused BEAM conversations and fictional observations · Independent review pending

**Keep the original draft order.** Qwen linked 1,434 of 1,530 proposed events to a statement. Sorting those lines by source position gave 23.09% on the ordering diagnostic. Taking the first-ranked statement gave 23.28%. The unchanged draft scored 23.52%.

The same result applies to both BEAM versions. This isolates ordering with saved judge decisions. No new full-suite grade. The [earlier 62.43%](../beam-m3/README.md) remains historical.

## What limited recall?

The original judge matched **224 of 1,536 expected events** to a draft line. In 81 of 200 questions it matched none. Sorting cannot add an event. A missed match can also mean that the draft used different words or the evaluator failed to recognize it.

For the 1,312 unmatched events, the [first-pass check](first.csv) found three groups.

| Where the chain stopped | Events |
| --- | ---: |
| No qualifying wording match in the cited material | 263 |
| Wording matched in the graph but the selected reports lacked a match | **838** |
| Matching wording reached Luna but no answer line matched | 211 |

This is a post hoc word check. It cannot determine whether an excerpt really described the right event. For these 1,049 graph matches, limiting the selected reports to the visible user text lost no additional matches. A [different search and excerpt strategy](../temporal-action-dials/README.md) previously showed clipping losses. The two diagnostics used different readers, packets and matching rules.

## What did the smaller statements change?

We kept the report and split likely second subjects into new source-addressed clauses before reading questions. The extra split added 2,896 spans across 100 conversations. It changed 71 candidate lists and only 24 first choices on the ordering task. We then gave local Qwen3.5 9B one event at a time, no examples, up to three options and permission to abstain. The two passes stayed within 32,000 characters in total.

| Ordering method | Links / 1,530 | Mean normalized ordering | Strict support / 1,536 |
| --- | ---: | ---: | ---: |
| Original draft | — | 23.52% | — |
| First ranked, parent spans | 1,518 | 23.23% | 135 |
| First ranked, smaller spans | 1,518 | 23.28% | 135 |
| Qwen, smaller spans | 1,434 | 23.09% | 132 |

Qwen improved 33 questions, tied 133 and worsened 34 against the smaller-span ranker. The estimated change was −0.19 percentage points (paired 95% interval −0.60 to +0.21). Twelve proposals had no option and 84 more got no selection. The earlier [grouped Qwen comparison](../temporal-timeline-axes/README.md) scored 22.95% under different prompt conditions.

Of the 224 aligned lines, 202 had a qualifying wording match somewhere in the cited material. Only 87 had one within their own options. Qwen and the first-ranked selector each retained 63, trading eight gains for eight losses. This check follows each line individually. The table instead pools all selected statements per question and matches distinct citation groups.

[Plan](plan.md) · [Methods and proof scope](methods.md) · [Paired intervals](changes.csv) · [Question scores](scores.csv) · [Routing across all 2,000](route.csv) · [Line audit](audit.csv)

## Fictional police reports

The table counts links to other witnesses, in the order correct / wrong / withheld. Fifteen of 18 targets had a counterpart available at receipt and all 18 did at final review.

| Rule | At receipt | Final review |
| --- | ---: | ---: |
| First ranked | 7 / 8 / 3 | 9 / 9 / 0 |
| Qwen | 5 / 5 / 8 | 10 / 5 / 3 |
| Qwen with unanimous history required | 4 / 0 / 14 | 9 / 0 / 9 |
| Graph alone | **10 / 0 / 8** | **15 / 0 / 3** |

Final review offered Qwen at least one graph-supported option for 13 targets. The graph could resolve 15. At receipt those numbers were nine and ten. Vehicle identity was ambiguous in seven cases then three. No conflicting histories were detected. The fixture is small and synthetic.

[Witness results](reports.csv) · [Candidate availability](reachable.csv) · [Individual choices](report-links.csv)

## Next experiment

Start from the source before drafting the answer. Retrieve candidate actions from the question and the graph independently, then combine them within the same budget. Keep a proposal even when it was absent from the first draft. Test whether this recovers missing events without doubling up on one action or treating a plan as an occurrence. Preserve unanimous graph witnesses in the fictional case.
