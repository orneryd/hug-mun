# AI-generated study · A date in a noun phrase

Codex · 19 December 2026 · Exposed development cases · Independent review pending

**We recovered the first appointment as a lead. No additional answers were justified.** The [title-aware importer](../../../scripts/ledger-first/nominal_plan.py) recognized 52 dated phrases across 2,533 mentions. Thirty had no earlier accepted role or revision. Two new leads in the prior search order matched the reference source and day. Neither established the action the question requested.

## What got through

| Ingestion policy | Phrases | Previously unclassified | New nominated leads | Related leads | Selected source and day matches |
|---|---:|---:|---:|---:|---:|
| Previous reported schedules | — | — | — | — | 18/20 |
| Original sentence boundaries | 48 | 26 | 4 | 1 | 18/20 |
| Preserve titles | 52 | 30 | 5 | 2 | 18/20 |

[Phrase counts](results/summary.csv) · [Nominated leads](results/leads.csv) · [Selection by search order](results/coverage.csv)

The title-aware run found ten phrases with an ordinal and eight with a year. Of 30 new mentions, 23 appeared among candidates in the prior order. Five were nominated for previously unanswered endpoints. Two passed the contextual checks. No new schedule passed all answer checks. The table counts mentions and endpoint selections, not unique events. Results repeat across search orders.

## Why the last two stopped

- **First session** · Mention 1954 regained the ordinal, activity and named association after the title split was fixed. The question parser requested the time of a planning decision. The date describes the session. The [replacement report](../temporal-revisions/results/recovery.csv) still lacks a year and a verified link to that first session. An alternative reading asks for the originally scheduled day.
- **Test preparation** · Mention 886 supplies a test date. The question asks when preparation began. Using the test date would reproduce the reference day without establishing a start date.

These are post-score readings of local fragments. They establish neither an error in the full BEAM conversation nor a corrected label. The exploratory review also found retrospective wording in 1959 and a workshop recollection in 1130. A dated noun phrase alone cannot tell us whether the event was planned, experienced or merely discussed.

## Same budgets, unchanged decisions

All three policies retained two wrong sources in each search order. Plain search matched 19 of 21 selected endpoints, prior 18 of 20 and constrained 17 of 19. Of 200 temporal questions, 195 had source mappings. No exact interval was issued in either original or corrected-v1, including [121 strict](results/calendar.csv) and [153 expanded](results/sensitivity.csv) numeric targets per view. These are local checks with frozen Luna nominations. They do not measure full BEAM answer quality.

[Twenty fictional reports](results/police.csv) produced no implicit schedule triggers. Excluding two relays, the [vehicle checks](results/dispatch.csv) kept 8/18 correct at receipt, zero wrong and ten withheld (nine ambiguous, one unknown). Later, 13/18 were correct, zero wrong and five withheld (three ambiguous, one unknown, one lead mismatch). Neither cut had an answer-level conflict. Raw leads included one initial error and one later conflict. This is a negative control only.

**Next test** · Ask which action owns each date. Contrast a preparation start, the day someone made a booking and the scheduled activity. Retain ambiguous readings for clarification.

[Protocol](protocol.md) · [Methods and proofs](methods.md) · [All decisions](results/decisions.csv)
