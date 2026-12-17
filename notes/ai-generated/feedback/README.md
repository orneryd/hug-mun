# AI-generated study · Can MiniLM improve BGE-M3 searches?

Codex · 17 December 2026 · Exploratory · Independent review pending

**MiniLM feedback helped BGE-M3 recover all cited groups on three more questions.** Two gains came on 500K and one on 1M. No previously complete question was lost in the matched comparison. The result is small and uncertain. A complete question here means the selected text includes a source from every cited group. We did not generate answers or score event order.

| Main retrieval | Feedback source | 500K complete | 1M complete | 500K groups | 1M groups |
|---|---|---:|---:|---:|---:|
| BGE-M3 prefix | BGE-M3 prefix | 6/70 | 5/62 | 276/675 | 485/1,355 |
| BGE-M3 prefix | MiniLM | 8/70 | 6/62 | 276/675 | 516/1,355 |
| MiniLM | MiniLM | 8/70 | 5/62 | 285/675 | 523/1,355 |
| MiniLM | BGE-M3 prefix | 7/70 | 4/62 | 280/675 | 502/1,355 |

The main comparison holds dense retrieval at 35 messages. Mixing models adds one five-hit search. Giving the single-model controls all 40 dense hits did not change their complete counts under the same reranker limit. With all 70 longer questions included, the gain was one under strict ID matching and zero under permissive matching.

## What happened

- On 500K, MiniLM feedback added the missing first group for question 21 and seventh group for question 48. Gains and losses elsewhere balanced out in total groups. The difference in complete questions was +2.86 percentage points, paired 95% bootstrap interval 0 to +7.14, sign p = 0.50.
- On 1M, it recovered group three for question 43. The difference was +1.61 points, interval 0 to +4.84, sign p = 1.00. Questions 33 and 59 accounted for 24 of the 31 net additional groups. They remained incomplete.
- Using BGE-small feedback with MiniLM reached 11/70 on 500K but 4/62 on 1M. This was one of 16 pairings on familiar data. Selecting the best method per split would overstate the evidence.

## Does the extra lookup matter?

The wider comparison lowered the common reranker limit on 500K question 33 from 75 to 71, dropping group one for BGE-M3. That explains why its baseline here is six compared with seven [previously](../embeddings/README.md). A [separate sensitivity check](sensitivity.md) restricted the comparison to two models with 40 hits per channel and recalculated a shared cap. Compare within each table.

| BGE-M3 hybrid with | Calls | Requested slots | 500K | 1M |
|---|---:|---:|---:|---:|
| BGE-M3 dense and feedback | 3 | 120 | 7/70 | 5/62 |
| BGE-M3 dense and MiniLM feedback | 4 | 125 | 9/70 | 6/62 |
| MiniLM dense and feedback | 3 | 120 | 8/70 | 4/62 |

The four-search advantage survived the cap change. Using MiniLM for the dense list as well removed the extra lookup but lost two complete questions on 1M relative to the four-search approach. This changes the dense channel too. We cannot isolate the effect of call count alone.

**Next test.** Keep the four-search combination as a Hug-Mun candidate. Compare against MiniLM alone on untouched conversations with a fixed vocabulary, log the cost of maintaining and querying both indexes, and blind the reader to the method. Evaluate actual event order before changing a default. This experiment supplies no evidence for a database engine fix.

[Protocol](protocol.md) · [Methods and attribution](methods.md) · [All pairings](summary.csv) · [Questions](by-question.csv) · [Sensitivity results](check-summary.csv) · [Sensitivity questions](check-by-question.csv)
