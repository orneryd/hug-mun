# AI-generated study · Should Qwen see the earlier chain?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep the earlier-action lookup for retrieval. This test gives little reason to send every matching history to Qwen.** Giving it past actions changed six of 400 evidence packets, all on update questions. It recovered one missing number through an unsupported causal interpretation. No ordering question gained evidence.

[Design](protocol.md) · [Methods and data](methods.md) · [Lean checks](axioms.txt) · [Prior study](../dual/README.md)

## Why the one extra hit matters

On 500K-08, question index 10, the speaker reported study time and a quiz score in adjacent clauses. The question needed both. The earlier history prompted Qwen to suggest that the study time caused the score increase. This brought the score into the evidence. The text establishes two observations. Their causal relationship is unknown.

The [blind inspection](review.csv) had already marked pair 09200c4 as lacking causal support before comparing votes. The [original cue](../dual/proposals.csv) recognizes an increase. That establishes a direction of change, which by itself cannot identify a cause. Both simple adjacency and lexical expansion recovered the number too. The result exposes a gap between useful retrieval and faithful classification.

## BEAM comparison

| [Evidence strategy](coverage.json) | Cited ordering groups | Updates with required numbers visible |
|---|---:|---:|
| [Earlier occurrence model](../occurrence/README.md) | 912/2,590 | 143/164 |
| Dual timeline alone | 937 | 143 |
| Dual plus previous Qwen batches | 937 | 143 |
| Dual plus Qwen one pair at a time | 937 | 143 |
| Same with earlier reports shown to Qwen | 937 | 144 |
| Earlier-action lookup at retrieval plus single pairs | 947 | 143 |
| Same with earlier reports shown to Qwen | 947 | 144 |
| Dual plus deterministic neighbors alone | 937 | 144 |

The primary subset repeated the same pattern. With earlier-action retrieval, both single-pair arms found 879/2,311 cited groups and numeric coverage went from 133 to 134/151. The all-question numeric change was +0.61 percentage points, paired 95% bootstrap interval 0 to 1.88. On the [32 token-capped questions](capped.json), showing Qwen history changed zero reader prompts with retrieval held constant. This study measured evidence only. There is no new answer score or official evaluation.

## What changed inside ingestion?

* [699 pairs](links.csv) produced 885 single-pair BEAM requests. Only 186 pairs had earlier history. Of the remaining 513, 35 lacked a participant phrase and 478 had no qualifying earlier match.
* [Qwen changed 25 decisions](summary.json) among those 186. Admission changed 16 links in [13 conversations](stores.csv), adding 11 and removing five. The prior batched arm had 86 links. The new arms kept 46 without history and 52 with it. Counts alone cannot establish precision.
* On 24 of the 25 disagreements, a vote-blind Codex review left four unclear. On the other 20, raw agreement went from 11 to nine and agreement after admission from ten to 11. Both newly admitted causal suggestions in this review lacked explicit causal support. The cases were selected for disagreement.
* On [24 synthetic examples](controls.csv), raw agreement went from 16 to 15 and agreement after admission from 14 to 15. The lexical rule with admission scored 22. On the 19 contrasting histories alone, admitted agreement rose from nine to 12. The earlier [20/24 single-pair diagnostic](../dual/format.csv) used different wording and input structure.

## What is safe to remember?

An attempted repair can extend the bike's event history while leaving its confirmed state unchanged. [Ten new proofs](../../../evidence/identity/Context.lean) cover selection and state isolation. The compiled selector reproduced all 699 histories. It cannot prove that the phrase identifies the right bike or that one event caused another.

**Next test.** Keep two facts reported together retrievable as a pair. Require separate evidence for causation. Compare that rule against ordinary neighboring clauses, including different objects, conflicting outcomes and claims recorded out of order. Measure incorrect causal claims separately from evidence visibility.
