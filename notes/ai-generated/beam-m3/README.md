# AI-generated study · What helped Luna on BEAM?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Combining BGE-M3 and keywords improved event ordering from 22.36% to 24.44%.** It also reduced timelines with zero matched events from 90 to 71 of 200. Across all ten abilities the gain was 0.59 percentage points. The overall interval includes zero. These results support a follow-up on timelines. They do not establish an overall winner.

[Interactive report](index.html) · [Paired comparisons](paired.csv) · [Source coverage](coverage.csv) · [Candidate depth](depth.csv) · [Budget](budget.json) · [Methods and citations](methods.md)

## What did each change buy?

Each row covers the same 100 conversations and 2,000 questions. Mean credit includes partial answers. The last two columns compare against the indicated earlier condition in percentage points. Row links open the question records.

| Method | Mean credit | Full credit | Event order | Compared with | Change | Paired 95% interval |
|---|---:|---:|---:|---|---:|---:|
| [Keywords](../beam-full/scores.csv) | 61.66% | 890 | 22.36% | — | — | — |
| [BGE-M3 alone](dense/scores.csv) | 61.43% | 893 | 23.11% | Keywords | −0.22 | −1.40 to +0.93 |
| [Hybrid search](hybrid/scores.csv) | 62.25% | 897 | 24.44% | Keywords | +0.59 | −0.62 to +1.78 |
| [Hybrid with event labels](events/scores.csv) | 62.43% | 909 | 23.52% | Hybrid | +0.18 | −0.86 to +1.20 |
| [Labels plus episode openers](timeline/scores.csv) | 61.88% | 894 | 23.28% | Labels | −0.55 | −1.72 to +0.62 |

Hybrid improved 396 answers, tied 1,262 and hurt 342 relative to keywords. For ordering alone the counts were 83, 58 and 59. The ordering difference was +2.08 points with a paired interval of +0.80 to +3.33. This is one of multiple exploratory comparisons on previously studied data. No external certification or independent human judgments.

The [additional predictions](controls.md) were mixed. Hybrid beat dense by 0.81 points overall (−0.33 to +1.97). Labels gave updated facts +0.17 points (−3.75 to +4.00). Walking to the episode opener moved ordering by −0.23 points (−1.52 to +1.07). The highest overall mean came from labels, but that method fell to 48.90% on 10M versus 51.78% for hybrid.

## Why are timelines still hard?

Think of a bike that broke, went to the shop and came back repaired. A query about its latest condition might need just the repair message. A complete history needs each step. Retrieving several messages about the same step can fill the reading window while leaving the rest of the story out.

- **Updates.** For 180 questions with distinct, unambiguous update sources, hybrid showed at least one cited update on 170. Luna averaged 78.04% on those and 30% on the ten remaining questions. These groups can differ in difficulty. Twenty other questions had missing, ambiguous or overlapping labels for this diagnostic. All 200 counted in the answer scores.
- **Timelines.** Hybrid included a passage from every cited group on 4 of 200 ordering questions, versus 3 for keywords. Across questions, hybrid covered 20.84–20.96% of cited groups on average, depending on repeated-ID handling. Eight questions had ambiguous sources and one had a missing group. On 40 questions with at least one cited source present, the judge still matched zero events. A displayed message can be truncated, the reader can omit a detail and the matcher can reject a paraphrase.
- **Capacity.** At least 34 questions require more than 24 distinct messages to cover every annotated group, even allowing any occurrence of a repeated ID. One requires at least 83. Complete citation coverage is a diagnostic. An alternative passage can support the same answer.

## Would searching deeper help?

In an additional offline check we scored all stored dense vectors against each ordering question. For all 200 ordering questions, the top 24 messages matched the native dense search as a set. With the same vectors, a wider candidate pool exposed more sources.

| Dense candidates per question | Mean group coverage, strict | All groups available |
|---|---:|---:|
| 24 | 20.27% | 6/200 |
| 48 | 30.35% | 8/200 |
| 96 | 45.30% | 26/200 |
| 192 | 60.44% | 55/200 |
| 384 | 76.90% | 83/200 |

This measures availability before the reader budget. Luna never received those wider lists. No higher answer score follows from this check alone.

**Next test.** Retrieve 96 candidates, collapse repeated descriptions of the same event and choose short evidence from distinct dates and topics within the same 16,000 characters. Compare that against the current hybrid run. Separately review cases where the judge rejected all matches despite relevant sources. The present experiment does not isolate a need for database-level edge-to-edge traversal.

## Verification and cost

The [dataset audit](datasets.csv) reproduced all 2,000 original keyword rankings. Each of the 8,000 new answers was generated once. All 42 answers at the token limit were kept. The judge retried 22 transport failures. The replay matched every recorded evaluation and all 160 cells in 16 upstream workbooks. The four conditions used 74,762 recorded responses, including 66,762 judging calls.

Returned token estimates were USD 19.36 for this round. The conservative meter totals USD 24.7946 against USD 50 including prior experiments and reservations for transport uncertainty. This is an estimate. Raw responses and vectors live under the ignored local research directory. Per-condition workbooks, numeric scores and usage counts are in this study beside the analysis.
