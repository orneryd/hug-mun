# AI-generated study · Does searching each section help?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep global search as the default for this task.** Ten section searches per channel recovered one extra complete question on 500K and none on 1M. A complete set contains at least one user message from each [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) source group. No answer model was evaluated.

| Stage | Global 500K | Sections 500K | Global 1M | Sections 1M |
|---|---:|---:|---:|---:|
| Matched search candidates, primary | 4/70 | 5/70 | 1/62 | 1/62 |
| Ranked hits within budget | 4/70 | 5/70 | 1/62 | 1/62 |
| Mix in conversation openings | 6/70 | 7/70 | 1/62 | 1/62 |
| Mix in section openings | 8/70 | 9/70 | 4/62 | 4/62 |

Both arms requested 120 slots and reranked the same number of distinct candidates per question. Each of the last three rows independently packs up to 20,000 characters. The final two can add messages outside search results. Dropping the distinct-count cap did not change the primary complete counts. Four 1M conversations reused IDs. Including them gave both searches 1/70 before packing and 4/70 to 5/70 with section openings, depending on how repeated IDs were interpreted.

## Why one extra question matters

Question 64 in 500K needed five groups. The only source for group three was the 17th user message in section four. It ranked second in that section’s keyword results and missed every global list. The global list had room left when packed alone. A larger text budget would not have supplied that missing candidate.

The gain was one question with no losses. The primary change was +1.43 percentage points on 500K, with a conversation-resampled 95% interval of 0 to +4.29 and exact sign p = 1. On 1M no complete outcomes changed. That does not establish equivalence. Both datasets were previously examined.

## Why the gain may not repeat

- Before packing, section search covered fewer groups on both splits, 242 versus 249 of 675 and 400 versus 402 of 1,355. The extra complete question masks other losses. With section openings, coverage was 285 versus 282 and 491 versus 494.
- Even allowing evidence from either matched list would leave 401 and 901 groups untouched. This [post hoc check](overlap.csv) could complete only 5/70 and 1/62 questions before packing. Neither search had enough information for most questions.
- Calls rose from 3 to 30 per question. Median summed search time rose from 15.7 to 116.0 ms on 500K and from 39.2 to 328.6 ms on 1M. These [timings](timing.csv) cover all 70 questions per split on a shared machine. They exclude indexing and inference.

## Next hypothesis

The searches may miss events described with different words from the question. Test a short event description for each passage in Hug-Mun. Search those descriptions, return only the underlying original messages and keep the same candidate count, calls and character cap. Record extra indexing work. Check evidence recovery before evaluating generated answers. The current results do not justify a new NornicDB primitive.

[Plan](protocol.md) · [Methods and sources](methods.md) · [All results](summary.csv) · [Question details](by-question.csv) · [Per-query costs](costs.csv) · [Previous comparison](../ordering/README.md)

Run `python3 scripts/scoped/replay.py` from the repository or extracted package root.
