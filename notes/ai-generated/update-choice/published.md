# AI-generated audit · What does a near-perfect ordering score measure?

Codex · 17 December 2026 · Independent review pending

The [past.dev run](https://github.com/pastdotdev/benchmarks/blob/b3971de539aac109448f00ca124b023f2a89a7cb/beam/README.md) reports the highest complete four-split result found in this search. This vendor comparison is not a common-harness leaderboard. Recalculating the 2,000 saved scores with their stored verdicts gives 90.0167% mean credit and 1,557 questions at full credit. The remaining 443 received partial or zero credit. We did not regenerate or independently judge their answers.

| Split | Mean credit | Full-credit answers | Event-ordering mean | Knowledge-update mean |
|---|---:|---:|---:|---:|
| 100K | 92.08% | 319/400 | 100% | 89.38% |
| 500K | 89.63% | 549/700 | 100% | 86.07% |
| 1M | 90.65% | 541/700 | 99.81% | 85.71% |
| 10M | 85.03% | 148/200 | 100% | 92.50% |

In this implementation, [dataset.py](https://github.com/pastdotdev/benchmarks/blob/b3971de539aac109448f00ca124b023f2a89a7cb/beam/dataset.py#L375-L395) passes ordering_tested to [the answer prompt](https://github.com/pastdotdev/benchmarks/blob/b3971de539aac109448f00ca124b023f2a89a7cb/beam/exabase_prompts.py#L41-L51). [The scorer](https://github.com/pastdotdev/benchmarks/blob/b3971de539aac109448f00ca124b023f2a89a7cb/beam/scoring.py#L25-L36) also uses that field as its reference. All 200 annotations matched the saved reference in sequence. On 198, every topic also carried an ordinal prefix. Directly passing these lists to the normalized rank formula gives 1.0 on all 200, and reversing them gives 0.0. This tests the formula after matching. It does not show that the model copied the list, or reproduce the end-to-end judge. The ordering result cannot by itself demonstrate discovery of the events. The vendor documents its [annotation guidance and shared answer and judge model](https://past.dev/benchmarks). The guidance is on the answer side, not proof of leakage into storage.

The [same adapter](https://github.com/pastdotdev/benchmarks/blob/b3971de539aac109448f00ca124b023f2a89a7cb/beam/dataset.py#L326-L344) also derives the knowledge-update cutoff from annotated turns when present. A deployment may know a query time. An unaided reader answering the same question without that cutoff solves a different task. [Mastra](https://mastra.ai/research/observational-memory-beam) reports 80.6% at 1M using a different configuration. [Krusch](https://krusch.dev/articles/iclr-2026-beam-closed-system-benchmark) separately discusses annotation-blind comparisons and oracle controls. Accessed 17 December 2026.

Temporal knowledge graphs already have prior art, including [Rasmussen et al., Zep](https://arxiv.org/abs/2501.13956). A narrower contribution worth testing is whether enforced intervals, source-backed correction scope and explicit ambiguity handling improve smaller readers after removing answer-side hints. The results do not establish novelty or superiority.

[Recalculated scores and input hashes](audit.json) · [Independent arithmetic](../../../scripts/update-choice/audit.py). Run with the pinned pastdotdev/benchmarks checkout, 100K parquet file, 500K and 1M parent directory containing one data.parquet per split, and directory with both original 10M shards. Dataset sources are in the [study](README.md).
