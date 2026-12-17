# AI-generated study · Can Luna answer the full BEAM suite?

Codex · 17 December 2026 · Exploratory · Independent review pending

**61.66% mean credit across all 2,000 questions.** Luna earned full credit on 890, partial credit on 790 and zero on 320. The conversation bootstrap interval is 60.30–63.01%. This is an independent run with the [authors’ scoring code](methods.md#scoring). There has been no leaderboard submission or human adjudication.

[Interactive results](index.html) · [Every score](scores.csv) · [Summary and review cases](summary.json) · [Methods](methods.md) · [Usage](usage.json)

## What did we test?

NornicDB searched each conversation by keyword. Luna saw up to 24 excerpts in time order, capped at 16,000 characters, plus the question. GPT-4.1 mini judged the answer. No answer keys or special hints about which events to order went to Luna. This tests one retrieval and reading setup. It leaves embeddings, a structured event ledger, model-size comparisons and graph traversal for separate experiments.

The [earlier model study](../model-matrix/methods.md) supplied controlled histories. Its perfect cases concerned a much smaller task. We had already explored these BEAM splits, so this run establishes a baseline with prior exposure.

## How much did length matter?

Each conversation contributes two questions for each of ten abilities. Split links open the original reporting script’s workbooks. The pooled figure weights by question count.

| Length | Conversations | Mean credit | 95% interval | Full credit | Capped |
|---|---:|---:|---:|---:|---:|
| [100K](100K.xlsx) | 20 | 63.01% | 60.11–65.79% | 183/400 | 1 |
| [500K](500K.xlsx) | 35 | 64.58% | 62.01–67.08% | 343/700 | 9 |
| [1M](1M.xlsx) | 35 | 60.81% | 58.53–63.13% | 289/700 | 4 |
| [10M](10M.xlsx) | 10 | 51.70% | 47.99–55.20% | 75/200 | 0 |

The longest set had the lowest mean. It contains different questions and just ten conversations. Length alone cannot explain the difference from these data.

## Where did it struggle?

| Ability | 100K | 500K | 1M | 10M | All, 200 each |
|---|---:|---:|---:|---:|---:|
| Knowing when to abstain | 87.50 | 96.43 | 95.71 | 100.00 | 94.75 |
| Preferences | 85.63 | 91.37 | 81.79 | 52.50 | 82.98 |
| Updated facts | 68.75 | 73.81 | 76.43 | 80.00 | 74.33 |
| Finding facts | 77.29 | 75.06 | 64.33 | 71.25 | 71.37 |
| Following instructions | 61.25 | 63.69 | 66.55 | 61.25 | 63.96 |
| Combining sessions | 70.07 | 61.96 | 61.68 | 31.00 | 60.39 |
| Resolving contradictions | 57.19 | 57.14 | 48.57 | 47.50 | 53.19 |
| Reasoning about time | 55.63 | 51.55 | 47.62 | 26.25 | 48.46 |
| Summaries | 46.62 | 50.40 | 43.57 | 25.65 | 44.78 |
| Event order | 20.16 | 24.36 | 21.83 | 21.64 | 22.36 |

Figures are percentages of available credit. As [predicted](protocol.md), ordering and combining sessions trailed updated facts overall. Combining sessions narrowly beat updated facts at 100K. The separate [published-run audit](../update-choice/published.md) documents different model and annotation access in a high-scoring public run. A direct system ranking would be misleading.

## Why inspect event matching first?

Across 200 timeline answers the pair judge matched an average of **13.28% of reference events per answer**. On 90 it matched none. Missing and extra events affect the 22.36% ordering score. It cannot tell us how well Luna would sort a correct set of events.

An exploratory cross-check found **six** timelines with full credit from the separate whole-answer rubric and zero matched events. For example, on 100K conversation 1, ordering question 1, the reference breaks a budgeting project into feature development, error handling and deployment. Luna grouped the work differently. The rubric gave 100%, event recall was zero and the reported ordering score was 12.5%. The [upstream evaluator](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/compute_metrics.py#L396-L437) asks two different questions. Does a line describe the same event as a reference? Does the answer as a whole cover a rubric item? Neither settles which description a human would accept. We kept the original rank metric.

**Next test.** Blind two reviewers to machine scores on the six disagreements plus randomly selected matched and unmatched cases. Mark whether each reference event appears in the source, in the packed excerpts, and in the answer. Then check order among agreed matches. If the excerpts lack key events, compare keyword retrieval with a question-independent event index at equal reading budget. If good excerpts are present, test reader grouping before adding database primitives.

## Checks and budget

All 19,174 calls replayed from saved responses with matching request hashes. The upstream dispatcher reproduced every live evaluation. All 40 workbook cells agreed with the per-question calculation. A second replay from the private local archive reproduced the score CSV, usage and call digests byte for byte. No paid retries or missing questions.

Estimated USD 4.83 of 15.00 using reported tokens. Luna generated 2,000 answers. GPT-4.1 mini made 6,046 rubric and 11,128 pair judgments. We kept every first answer, including 13 summaries and one preference answer that reached the token cap. Even full credit on those 14 would add at most 0.36 percentage points. Local raw conversations, responses and logs remain outside Git.
