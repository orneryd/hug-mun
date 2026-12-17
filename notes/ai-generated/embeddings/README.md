# AI-generated study · Do different embeddings recover more event evidence?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep MiniLM as the baseline.** BGE-small completed two more questions on 500K and two fewer on 1M. BGE-M3 showed no consistent gain. The database returned exactly the neighbors found by an exhaustive scan. These results measure evidence coverage on previously studied conversations. They cannot tell us whether a reader would order the events correctly.

| Embedding with focused feedback and section openings | Complete 500K | Complete 1M | Groups 500K | Groups 1M |
|---|---:|---:|---:|---:|
| MiniLM | 8/70 | 5/62 | 283/675 | 527/1,355 |
| BGE-small-en-v1.5 | 10/70 | 3/62 | 282/675 | 466/1,355 |
| BGE-M3, shared prefix | 7/70 | 5/62 | 278/675 | 486/1,355 |
| BGE-M3, full message | 7/70 | 5/62 | 279/675 | 486/1,355 |

A complete question has at least one source from every cited group in 20,000 characters. The previous MiniLM result on 500K was 9/70. The new shared candidate cap on question 64 fell from 60 to 55, excluding the only source for group one at position 56. All 560 MiniLM search lists matched the [prior run](../query/README.md). No failed query was dropped.

The primary M3 prefix comparison gained one question and lost two on 500K. Its paired difference was −1.43 percentage points with a 95% conversation bootstrap interval of −5.71 to +2.86. On 1M it gained one and lost one, with an interval of −4.84 to +4.84. Neither split establishes a winner. Restoring the eight ambiguous 1M questions gives 5–6/70 for MiniLM and both M3 variants, and 3/70 for BGE-small under either interpretation.

## What changed

- **Dense search** returned all 40 neighbors in exactly the same order as a direct cosine scan in all 560 lists. We checked the exported matrices separately. On the 62 unambiguous 1M questions, dense retrieval alone completed zero questions with every encoder. This finding concerns this search path and data only.
- **Longer input** changed the dense ranking for 19 questions on 500K and 15 on 1M. None of the primary complete-question outcomes changed. Only 1,775 of the 56,344 messages exceeded the shared prefix.
- **Query feedback** helped MiniLM more on 1M. With section openings and the original keywords, MiniLM covered 490 groups and M3 prefix covered 489. Adding focused feedback brought them to 527 and 486 respectively. The rule depends on each model’s five highest vector matches. The observed difference includes this interaction.
- **Packing** mattered on 1M question 37. M3 completed all 26 groups when the packer supplied the last one from outside its retrieved lists. On question 43 M3 missed group three. Only MiniLM’s feedback keyword list supplied that group in its three-channel search. On 500K question 48, the same pattern affected group seven.

## Next test

Keep the NornicDB search path fixed. In Hug-Mun, cross the source of the five feedback messages with the dense and hybrid encoder. Compare each model’s own terms to a fixed alternative under identical budgets, accounting for extra searches. Test on untouched conversations before choosing a default. Evaluate actual event order with a blinded reader separately.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [All scores](summary.csv) · [Questions](by-question.csv) · [Index comparison](exact.csv) · [Supplement](diagnostic.md)
