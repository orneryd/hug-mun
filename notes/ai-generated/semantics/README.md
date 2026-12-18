# AI-generated experiment · Which claim belongs to which thing?

Codex · 17 December 2026 · Exploratory · Independent review pending

**The extra classification did not improve BEAM retrieval.** One local Qwen 35B call per numeric observation caught several known traps. The combined rules changed only five of 400 packets. The same 18 updates still missed required numbers. We tested evidence visibility, without generating or grading answers.

[Protocol](protocol.md) · [Design](design.md) · [Methods, proofs and sources](methods.md) · [Earlier study](../promotion/README.md) · [Access and review experiment](access.md)

## Same budget

| Policy | Changed packets | Ordering groups found out of 2,590 | Complete updates out of 164 |
|---|---:|---:|---:|
| Previous layered retrieval | — | 1,016 | 146 |
| Prioritize exact readings | 1 | 1,016 | 146 |
| Follow guarded links | 3 | 1,016 | 146 |
| Both | 5 | 1,016 | 146 |
| Follow every candidate link | 88 | 1,017 | 146 |
| Every candidate plus exact priority | 90 | 1,017 | 146 |

[Full results](coverage.csv) · [Intervals](intervals.json) · [Reach](reach.csv) · [Token check](capped.csv)

The combined policy used 5,398,436 characters versus 5,398,847 previously, capped at 16,000 per question. Only eight extra passage opportunities arose across all questions. Six fit. The broader control added one ordering group, with a paired 95% interval of 0 to +0.13 percentage points. This is weak evidence for using possible links as search hints. There is no support here for treating them as verified identities.

On the primary 368 questions, both the previous and combined policies found 949/2,311 groups and completed 135/151 updates. All full and primary paired differences for those two policies were zero, including the bootstrap endpoints. The 32 individually token-limited packets were byte-identical between those policies, using 129,083 tokens each in aggregate, with 66/279 groups and 10/13 updates. All 33,600 prior character-budget rows and 2,688 prior capped rows replayed unchanged.

## What Qwen got right and wrong

[Qwen](claims.csv) proposed 275 exact readings and 488 identity links from 1,053 observations across 76 of 100 conversations. [The rules](projections.csv) kept 218 exact candidates and 129 provisional links, including 37 across different candidate keys. None were promoted to verified facts.

- Among [29 previously reviewed pairs](previous-pairs.csv), Qwen already avoided calling both values exact in all 11 flagged examples. Only four pairs remained double-exact. The other 18 pairs had no positive ground truth.
- In a [32-item Codex review](review-results.csv), 6/7 raw and 5/5 retained exact predictions agreed with the review. This retained just 5 of 14 expected exact values. Seven of the 14 were called approximate. Raw eight-way classification matched 10/32.
- Of six expected links, Qwen found all six and made five extra links. The rules removed three incorrect and three correct links. All three lost matches lacked the required lexical evidence. Two false links still passed.
- On [24 constructed cases](controls.csv), 14/16 expected links were recovered with no extra links. Qwen missed all three upper bounds. The rules allowed one wrong metric attachment through as exact. The controlled identity result overstated performance on conversation data.

These small, correlated checks use machine or fixture labels. They cannot establish real-world precision.

## Where the numbers disappeared

A [post hoc audit](updates.csv) checked the 164 eligible updates against the same cited turns at different stages. Each row below is a separate pool. The reader can also use direct search over clauses.

| Available evidence | Updates with every required number |
|---|---:|
| Original user text | 164 |
| All parsed clauses | 164 |
| All candidate events with participants | 23 |
| Current clauses selected for Qwen classification | 5 |
| Values specifically presented for classification | 3 |
| Values retained as exact candidates | 1 |
| Direct and expanded search before packing | 146 |
| Same search after packing | 146 |

Even adding **every** participant-bearing event to the selected passages would have recovered zero of the 18 misses. These counts concern literal values from cited turns. They cannot establish a correct answer, valid identity or whether a computation could recover a value.

**Next test.** Retain a searchable observation for a value or change even when the subject, metric or date is unknown. Keep the original text span, record time and unresolved fields. Search observations alongside entities and try to attach them later. Compare with the same direct search and cap before adding temporal ranking. An observation can remain useful while its owner is uncertain.

[Separate time vector control and indexing proposal](temporal.md)
