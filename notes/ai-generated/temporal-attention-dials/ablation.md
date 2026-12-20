# AI-generated follow-up · What did attention itself contribute?

Codex · 19 December 2026 · Exploratory component removal after viewing the native comparison · Independent review pending

**Removing the attention term improved both retrieval measures.** The initial gain over native reciprocal rank fusion (RRF) could have come from any feature in the combined ranker. To isolate the gate, we replayed each query twice through NornicDB. The [runner](../../../scripts/ledger-first/dial_native.py) checked identical candidate IDs, order and fusion scores, then checked the Go scores against NumPy.

| Native top-five list | Correct source and day / 390 | Both endpoints / 195 |
| --- | ---: | ---: |
| Fused order | 98 | 21 |
| Reranked without the attention term | 118 | 29 |
| Reranked with the attention term | 103 | 21 |

[Scores](results/ablation-scores.csv) · [Choices](results/ablation.csv) · [Individual outcomes](results/ablation-hits.csv) · [Paired comparison](results/ablation-comparison.csv)

Turning on attention changed 61 first choices. Eight went from a miss to a match, 23 went from a match to a miss and 30 had unchanged hit status. The net difference was −15/390, or −3.85 percentage points. The exploratory 95% conversation bootstrap interval was −6.70 to −1.27 points. These reused questions cannot establish an effect on other data.

The [plan](ablation-plan.md) at f7469af preceded the [prediction seal](results/ablation-seal.csv) at 67e134c. Both arms used the same frozen coefficients. Only the multiplier of the attention-weighted field score changed to zero. The remaining linear score still saw the three field matches, temporal role, prior choice and RRF. The separately fitted four-channel linear baseline uses different features at retrieval and different coefficients.

The original and corrected views share the evidence and fixed verification outputs in the [study](README.md). Neither ranking supplied a new verified answer. The [scorer](../../../scripts/ledger-first/dial_score.py) also checked that all 40 fictional maneuver decisions were identical with attention disabled. The vehicle policy is independent of that score.

One possible explanation is that distinguishing a partially masked record from eight random alternatives rewards resemblance. Distinguishing two reports about similar actions may require evidence about the participant and date. A follow-up could train on competing records involving the same actor or activity and compare on fresh conversations with and without the earlier choice signal. Avoid assuming similar records describe different events.

Gabriel de Souza P. Moreira et al., [NV-Retriever, v2, PDF p. 3](https://arxiv.org/pdf/2407.15831v2#page=3), discuss relevant passages that lack a positive label. Their study concerns embedding training. In a temporal graph, a proposed negative may describe the same event from another perspective. Test an independently confirmed contrast such as a scheduled repair versus a completed repair before treating nearby passages as competing targets.
