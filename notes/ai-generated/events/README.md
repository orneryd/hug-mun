# AI-generated study · Do event descriptions help search?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep full-message search as the default.** An extractive event index recovered one extra question on 500K and none on 1M. It recovered exactly the same question as [searching every section](../scoped/README.md) with the original number of searches. The two gains cannot be added together.

A question counts when the selection contains at least one original user message from every group cited by [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM). No model generated or evaluated answers.

| Stage | 500K full | 500K events | 1M full | 1M events |
|---|---:|---:|---:|---:|
| Matched candidates, primary | 4/70 | 5/70 | 1/62 | 1/62 |
| Ranked messages within budget | 4/70 | 5/70 | 1/62 | 1/62 |
| Alternate early messages and hits | 6/70 | 7/70 | 1/62 | 1/62 |
| Alternate section openings and hits | 8/70 | 9/70 | 4/62 | 4/62 |

Both arms reused the same hybrid and vector results and performed one fresh keyword search per question. The fresh control reproduced all 140 previous keyword rankings exactly. Reranker counts matched per question. Each packing rule had 20,000 characters including separators. Opening rules can reach outside the ranked candidates. With repeated IDs included, both 1M arms scored 4/70 to 5/70 on the last row under strict and permissive interpretations.

## The gain and its limits

- Question 64 in 500K needed five groups. The third group’s message moved from outside the top 40 to rank 33. Its normalized representation shrank from 40 to 26 terms while retaining the same one distinct query term. Both lists already had enough space. Compression may have changed the ranking. This example cannot isolate which scoring factor caused it.
- The 500K matched comparison gained five individual groups and lost six. On 1M it gained 13 and lost 11. Both searches missed 421/675 and 936/1,355 groups. Changes in group counts rarely completed a question.
- The primary gain was +1.43 percentage points on 500K, paired 95% interval 0 to +4.29, exact sign p = 1. The 1M primary comparison had no changed complete outcomes. There is too little evidence to claim general improvement.
- The description channel used 49.0% and 51.7% of the control’s normalized terms. Parsing took 156 and 245 seconds in overlapping processes. The audit checked 1,154,916 token spans against original text. All matched. Another 67 messages lacked a detected action and retained their full text. A synthetic example showed that a correct text span can have an incorrect role.

## Next test

Separate the effect of shortening text from selecting event details. Compare the same extract length against a simple prefix and a seeded random selection from each message. Keep search calls, embeddings, candidate counts and reader budget fixed. Require improvement on new conversations before considering an event-specific database feature.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Results](summary.csv) · [Question details](by-question.csv) · [Extraction](extraction.csv) · [Search costs](costs.csv) · [Keyword timing](timing.csv)

Run `python3 scripts/events/replay.py` at the repository or archive root. It requires Python 3.10 or newer.
