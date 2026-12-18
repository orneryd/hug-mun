# AI-generated study · Does Luna improve temporal ingestion?

Codex · 18 December 2026 · Exploratory · Independent review pending

**Luna changed date labels without recovering any additional cited event groups.** All three approaches covered the same 169 of 195 eligible questions. The comparison tests selective date classification. It leaves event extraction, identity, measurement binding and most of ingestion unchanged.

[Protocol](protocol.md) · [Methods and reproduction](methods.md) · [Paired comparisons](comparisons.csv) · [Per-question grades](grades.csv) · [API usage](usage.json)

## Answer trial

Qwen answered from the selected evidence and Gemma graded locally. This is a 22-question mock trial from 11 conversations, not an official BEAM score. Corrections changed three scoring records only. The same answers were graded twice.

| Ingestion | Original points / 22 | Corrected points / 22 | Other eight conversations / 16 |
|---|---:|---:|---:|
| Deterministic | 12.5 | 12.5 | 8 |
| Qwen 35B assistance | 11.5 | 12 | 7 |
| Luna assistance | 11.5 | 12 | 7 |

Luna and Qwen had identical grades on every prompt under both label versions. Their evidence was identical on 19 of 22 prompts. In total, 35 distinct packets supplied 66 paired answer records. All 32 previous reader inputs were reused. Three new answers were generated. All answers finished normally. On corrected labels Luna scored higher than rules on 100K-01-1 and lower on 100K-04-2, with 20 ties. The difference in average credit was −2.27 percentage points with a descriptive paired 95% interval of −13.64 to +6.82. This small, selected sample does not establish superiority.

On all three corrected cases the reader gave the equivalent of 60, 47 and 11 elapsed days in every arm. Gemma treated the decimal weeks and whole weeks plus remaining days differently on the first item. The [previous review](../temporal-ingest/README.md) describes both grading sensitivity and the distinction between comparing two problem counts and counting activity between milestones.

Luna returned 745 valid classifications in 745 calls. At [published rates](https://developers.openai.com/api/docs/pricing), 157,898 input tokens and 3,725 output tokens cost an estimated USD 0.0176523. The conservative meter recorded USD 0.02159975 against a USD 2 limit. This covers the hosted classification step only.

## Ingestion and retrieval

| Measure | Rules | Qwen 35B | Luna |
|---|---:|---:|---:|
| Labels changed from rules out of 745 | 0 | 390 | 384 |
| Agreement with masked machine review out of 24 | 11 | 22 | 19 |
| Complete cited groups out of 195 | 169 | 169 | 169 |
| All parsed dates visible out of 59 | 36 | 36 | 36 |
| Exploratory channel union out of 195 | 172 | 172 | 172 |

[Classification](classification.csv) covered 4,266 dated reports. Both models reviewed the same 745. They agreed on 602. In 78 of the 143 disagreements, Qwen called a date an occurrence and Luna called it a reference. The [inspection](role-check.csv) uses Codex judgments made before this run. Removing four previously marked uncertain examples gives agreement of 9, 20 and 18 out of 20 respectively. This small development sample cannot establish general accuracy.

Of 200 temporal prompts across 100 conversations, three had ambiguous source IDs and two lacked usable mappings. [Retrieval](coverage.csv) used the same 16,000-character cap. Luna changed which turns appeared for 96 of 195 eligible prompts. Only 16 had a cited turn present whose date role Luna changed relative to rules. [Exposure](exposure.csv) reflects turn presence and can overstate quote coverage.

The [Luna trace](luna-trace.csv) has 600 snapshot traversals across 9,733 nodes and 8,372 report links. Traversal recovered two additional questions over direct repacking. Promotion changed 17 packets and added no complete questions. The [miss audit](misses.csv) still finds 12 of 26 missing a source outside the three retrieval lists and indexed graph combined. The [earlier union hypothesis](../temporal-ingest/union-plan.md) gained four questions and lost one for each arm. It has not been tested on unseen conversations.

## One failure with both reports in hand

In BEAM 100K conversation 2, temporal question 2, all three evidence packets included the two cited reports (user IDs 0 and 50). March 15 is the planned meeting. April 5 is the target for finishing the MVP to leave two weeks for testing and deployment. Both models marked both dates as planned. The reader interpreted April 5 as the end of testing and counted backward to March 22, giving seven days. The rubric treats April 5 as the start of testing and expects 21. The [source](../beam-full/methods.md) suggests the intended sequence without explicitly fixing the testing start. No labels were changed.

Test which milestone a date applies to and whether the next interval starts immediately or only sometime later. Keep stated bounds separate from inferred ones. When multiple schedules fit the source, score a conditional answer separately from an unsupported exact date.
