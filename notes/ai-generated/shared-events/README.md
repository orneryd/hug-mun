# AI-generated study · Can two searches meet at the same event?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep the original hybrid search first.** The shared event structure did not improve the parallel search. Preserving the original excerpts and filling spare space from the graph recovered three more cited event groups. This small difference is compatible with no improvement.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Counts](summary.csv) · [Paired intervals](intervals.json) · [Proofs](axioms.txt)

## Results under the same 16,000-character limit

| Evidence selection | Primary groups / 2,311 | All groups / 2,590 | Complete numeric evidence / 164 |
|---|---:|---:|---:|
| A · Hybrid, dense and date baseline | 1,043 | 1,114 | 158 |
| D · Previous parallel search | 1,022 | 1,094 | 158 |
| R · Add report chains | 1,021 | 1,094 | 158 |
| S · Also reconcile by shared action | 1,021 | 1,094 | 158 |
| N · Preserve A and add neighbors | 1,043 | 1,114 | 158 |
| M · Preserve A and prioritize neighbors containing digits | 1,043 | 1,114 | 158 |
| G · Preserve A and prioritize linked observations | 1,046 | 1,117 | 158 |

The primary prediction failed. S lost one group against D on the primary subset, with a paired 95% interval of −0.14 to 0.00 percentage points. Across all 400 questions, S changed 95 packets versus D, gaining on one ordering question and losing on one. S and R selected identical packets. S lost 20 groups versus A, with a paired interval of −1.51 to −0.08 points.

G added an average of 695 characters to A. G gained on three questions and lost on none against N, with a paired interval of 0.00 to 0.27 points. N and G differed by just 528 characters in total across 400 questions, with different allocations per question. At A's exact per-question length the protected methods return A by design. S then recovered 1,093 groups. These are retrieval diagnostics on 191 eligible ordering and 164 eligible update questions. A cited turn can count even if the excerpt misses the relevant fact. No answers were scored.

## Where the searches stopped

[Ingestion](stores.csv) preserved 806,668 clauses, including 82,543 classified occurrences. Of those, 69,118 had a provisional participant. There were 38,091 cross-turn report links, 230 dated observations and 844 possible state changes. The gate attached 36 attributed consequences and 14 outcomes from 91 proposals.

[Final-round traces](meetings.csv) show the distinction. Both searches actively selected the same clause for 328 questions. A temporal or report link reached a selected clause for 385. A cause or outcome link did so for just six. Zero questions had both paths reach the same action through links. No fact was verified. The earlier trusted-source requirements remain unmet even when the searches agree.

## Why this matters for ingestion

- **The three gains came from report history.** [Rechecking the added clauses by link type](gains.csv) recovered all three gains with report links alone. PRECEDES and facet references contributed none. These gains show coverage of more cited turns, with no guarantee the selected clause answered the question.
- **The cause and effect records lack identity evidence.** [All 50 accepted pairs](screening.csv) lacked a participant on at least one side. Of the 41 others, 16 had differing participants and 25 had a denied second occurrence. An outcome can involve a different participant or describe something that did not happen. These filters are conservative hypotheses. [Only one endpoint](endpoints.csv) was shared between PRECEDES and cause or outcome relations across the entire corpus, even after action mapping. The new report chains shared 61. Neither count measures whether the right path was retrieved.
- **The six missing updates were already parsed.** In the [post-run diagnostic](gaps.csv), every missing number appeared in a clause of a turn A had selected. Five were recoverable among immediate neighbors. In four cases, a single sufficient clause would fit the remaining budget. In two, the smallest sufficient clause required 16 and 9 more characters than remained. This check used reference answers. It is a measure of opportunity only.

## Next experiment

At ingestion keep a source-backed value with its subject, property, unit, time and update verb. Distinguish the thing acted on from the affected part. A bike and a chain can be different subjects in the same repair. Preserve negative results and leave missing roles unresolved. At retrieval keep A's turns and select the clause that states the requested property before spending space on neighbors. Compare with A at both budgets, measuring lost groups and incorrect subject bindings as well as recovered values. Use fresh held-out examples before drawing broader conclusions.
