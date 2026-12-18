# AI-generated study · Where does Luna help?

Codex · 18 December 2026 · Exploratory · Independent review pending

**Luna with wider search matched 56 ordered citation pairs, up from 32. Corrected answer credit stayed at 11.5/22.** Most of the extra matches came from keeping more evidence searchable. The extra matches rarely supplied two usable dates.

[Protocol](protocol.md) · [Methods, sources and proof scope](methods.md) · [Meter](usage.json) · [Hashes](hashes.csv)

## Choosing the reports

| Selector | Attempts | Matched both in order | Precision |
|---|---:|---:|---:|
| Qwen, previous strict candidates | 150 | 32 | 21.3% |
| Luna, same candidates | 85 | 34 | 40.0% |
| Luna, wider search | 106 | 56 | 52.8% |
| First choice, wider search | 155 | 58 | 37.4% |

[195 usable source mappings](matches.csv) from 200 temporal questions. The prediction on citation count and precision passed. The number of questions with a matching option in the shortlist rose from 41 to 77. With the same strict candidates, Luna abstained on 63 of Qwen's misses and two of its hits. With wider search it found 22 more matches than strict Luna, a gain of 11.28 percentage points ([paired 95% interval](paired.csv) +5.64 to +17.26). It found two fewer matches than first choice while making 49 fewer attempts. Only two of 19 same-turn cases matched under either model. Matching the cited report still leaves the interpretation of its contents open.

## Answering questions

| [Local Gemma credit](grades.csv), same 22 questions | Original | Corrected v1 |
|---|---:|---:|
| Previous Qwen reader | 10.5 | 11.5 |
| Luna reading identical Qwen packets | 10 | 11 |
| Luna choosing and reading, strict | 10.5 | 11.5 |
| Luna choosing and reading, broad | 10.5 | 11.5 |
| Broad plus calendar arithmetic | 11 | 11.5 |

The calendar variant gained on two corrected items and lost on two versus Qwen. The [paired interval](comparisons.csv) spans −13.64 to +13.64 percentage points. Only 11 conversations were graded. All packets used the same 16,000-character evidence cap. Source visibility stayed at 169/195 and full target date visibility at 36/59.

**Calendar success.** On 100K-01-1, Luna calculated 60 days from January 15 to March 15, 2024 even on Qwen’s earlier evidence. The new schedule rule independently returned eight weeks and four days. This is a planned interval. On 10M-03-2 the original grade increased by half a point after adding arithmetic even though both responses gave 11 days. The corrected grade did not change.

**A misleading win.** On 1M-02-2 Luna received full credit for reporting four days between sprint progress and a UI delay. Turns 1573 and 1581 describe the amount of delay. They do not date the two events. Qwen had withheld the interval. This [known ambiguity](../temporal-quantities/README.md) remains in both scoring versions. The judge's credit does not establish a factual improvement.

## Where the evidence stops

In a [post hoc check](matches.csv) of the 56 broad matches, only 26 pairs cleared both strict source checks. Thirteen pairs contained a full date in each selected piece, including seven that failed the source checks. Six pairs met both conditions. [Cypher](decisions.csv) calculated two broad intervals and a third with planned range ends enabled. The strict run had three, including a different case that wider selection missed. All three calendar outputs matched the corrected intervals. We cannot infer general accuracy from three outputs.

**Next experiment.** Keep Luna on unresolved references. Look for a directly supported date in neighboring assertions about the same event and distinguish dates, bounds and delays before the reader sees a proposed interval. Test the seven rejected pairs with two date strings as development examples. Require independent cases before drawing a broader conclusion.
