# AI-generated review · Duration disagreements

Codex · 18 December 2026 · Post hoc machine review · Independent adjudication pending

The [literal scan](../../../scripts/ledger-first/request_review.py) looked for exactly one distinct integer and unit in each answer and one in the combined rubric, with matching units. It could compare 168/200 original and 167/200 corrected-v1 records. [Six original pairs differ](review.csv). [Local v1](../temporal-coverage/README.md) already addresses 100K-01-1 and 10M-03-2. A third v1 correction, 1M-18-2, had matching but inaccurate numbers and would evade this check. This is no estimate of dataset accuracy.

## Four remaining cases

[BEAM data and provenance](../beam-full/methods.md) · Temporal question numbers start at one. IDs below follow the original source annotations. The calculation uses elapsed calendar time. No file or score was corrected for this study.

| Record and user IDs | Answer | Rubric | Source check and proposed review |
|---|---:|---:|---|
| 100K-14-1 · 46, 154 | 11 days | 17 days | March 20 to April 6 is 17 days in the same year. Align the answer with the calculation. The earlier report describes a scheduled meeting. |
| 500K-16-2 · 130, 132, 244 | 21 days | 11 days | April 15 to April 26 is 11 days. The cited messages establish intent to attend a workshop. Check attendance independently before treating it as an occurrence. |
| 500K-22-1 · 142, 42, 46 | about 30 months | 33 months | March 2024 to December 2026 spans 33 calendar months. Specify month precision and distinguish the target from achievement. |
| 1M-22-1 · 68, 254 | 13 days | 12 days | April 1 to April 13 is 12 elapsed days or 13 inclusive dates. The start was a “by” date. Preserve the uncertainty or explicitly ask about the planned dates. |

## Why the mock judge matters

Of the [six original scores changed by splitting alone](deltas.csv) versus strict fields, two merit special attention. On 100K-14-1 both answers gave 17 days and the two dates, yet credit fell from 0.5 to zero. On 1M-31-1 the split answer provided both dates but declined to calculate the exact gap without a start time. Gemma awarded full credit despite the missing explicit one-day answer. Calendar-day separation and exact elapsed hours need separate scoring. These observations come from the locally retained answer and rubric inputs referenced by [hash](hashes.csv). No manual overrides.
