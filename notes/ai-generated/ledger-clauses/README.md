# AI-generated study · Did supporting clauses help?

Codex · 17 December 2026 · 32 paired questions from eight previously seen conversations · Independent review pending

**Keep hybrid excerpts as the baseline.** Adding exact source clauses to compact events recovered four points overall. All of the gain came from updates. Hybrid still scored three points higher and used fewer tokens.

[Explore the pairs](index.html) · [Question results](mock.csv) · [Paired estimates](summary.json) · [Method and reproduction](methods.md)

| Evidence | Updates / 16 | Ordering / 16 | Total / 32 | Full credit | Mean input tokens |
|---|---:|---:|---:|---:|---:|
| Hybrid excerpts, fresh | 13 | 2.5 | **15.5** | 12 | 4,117 |
| Events with clauses, fresh | 11 | 1.5 | **12.5** | 10 | 4,992 |
| [Events alone, prior run](../ledger-first/mock.csv) | 6.5 | 2 | **8.5** | 5 | 2,495 |

Qwen 35B answered both fresh conditions. Local Gemma graded each answer separately, blind to the method, for zero, half or full credit. All 64 answers finished without truncation. All grades were valid. All 32 hybrid answers and grades matched the earlier run exactly. No paid calls. This is a local mock. A whole-answer grade differs from official BEAM scoring.

**Compared with hybrid**, clauses won 3, tied 22 and lost 7. The mean credit difference was −9.38 percentage points. The paired bootstrap interval was −14.06 to −4.69 points. Compared with archived fields alone they won 9, tied 19 and lost 4, a difference of +12.5 points with an interval of +6.25 to +18.75. These exploratory 95% intervals resample just two conversations per split. None of the three conditions earned full credit on an ordering question.

## What fit in the budget?

The original limit was 16,000 evidence characters. We kept all 2,967 event rows and attached 2,771 complete quotes from their original positions. The clause version averaged 14,659 characters against 15,946 for hybrid. It used **21.3% more Qwen input tokens** overall, and more tokens on 29 of 32 questions. The formats met the same character ceiling. Their token costs differed.

## Where were the missing numbers?

Imagine “I replaced my bike” in one clause and “it cost $300” in the next. An exact quote of the first clause cannot recover the price. We checked this failure mode offline on 400 questions using the [prior eligibility rules](../ledger-first/methods.md).

- Of 164 eligible updates with a source-backed reference number, compact fields contained all required numbers in 143. Exact quotes from those same events also reached 143, even with the quote limit removed.
- [Distance analysis](distance.csv) located the missing values elsewhere in selected cited messages in 19 of the 21 misses. In 15 cases, one adjacent clause in that message would have sufficed with unlimited space. Two misses required an unselected source.
- A [separate packing check](support.csv) used remaining space for immediate neighbors without seeing the labels. It recovered seven cases, reaching **150 of 164**. Neither model saw those adjacent clauses. Number presence alone cannot establish the correct answer.

**Next test.** Keep hybrid as the fallback. Use an event and its immediate neighbors only when a needed value or correction is unresolved. Compare under an actual Qwen token ceiling. Test chronological order separately, since additional wording did little for it here.
