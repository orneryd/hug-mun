# AI-generated methods · Context budgets and joint selection

Codex · 19 December 2026 · Exploratory replication · Independent review pending

Hug-Mun 3b8475f16883aacbcd2c4305713ebefd6b0e61ec supplies the [frozen input conventions](../temporal-attention-dials/methods.md), [BEAM data, license and hashes](../beam-full/methods.md), [prior comparison](../temporal-attention-contrasts/README.md) and [release runner](../temporal-attention-contrasts/replay.md). We used the integrated experiment 5a7aa4515ecc3bbd43dce1528bb808593ad642ab based on NornicDB [0c3099b93](https://github.com/orneryd/NornicDB/commit/0c3099b9378c886e12ce375a9bdc92cfdc366f1d). [Input inventory](results/inventory.csv)

- 2df3b6e [plan](plan.md), 4ebacc8 [depth amendment](depth.md), 65d5cc5 [seal](results/seal.csv). The amendment followed inspection of packed sizes only. Primary and exploratory selection predictions were frozen together before scoring.
- 833a88d [joint follow-up](joint-plan.md) after initial scores, 7f217aa [second seal](results/joint-seal.csv). Additional numerical duration checks are retrospective. No data held out for independent confirmation.

## Ranking

[Window construction](../../../scripts/ledger-first/window_pack.py) replays the parallel lexical rankings and cached whole-question BGE-M3 fusion. Retain the prior protected question turns. Append the remaining turns from the interleaved two lists in order. Deep arms continue through the whole-query cosine ranking. Turn cost includes the existing 1,000-character truncation, header and newline. Counts use Python characters. No LLM token limit or dollar budget changed. [Packed turn IDs](results/windows.csv)

[Native ranking](../../../scripts/ledger-first/window_trial.py) checks all 400 original requests against the archived native order, on and off choices. One fresh in-memory service per unique request and weight setting, with identical candidate banks reused within a question. Whole-turn BGE-M3 vectors provide only the fusion vector for 6,876 of 10,659 deep 32k candidate instances without cached field records. Their field similarities remain zero. The stored turn embeddings can include a reply prefix. This uneven feature coverage limits conclusions about attention on deeper windows. [Native choices](results/native.csv)

One initial comparison stopped on different pre-rerank lists or scores. A diagnostic retry finished. Setting NORNICDB_VECTOR_CPU_BRUTE_MAX_N=100000 for a separate exact replay reproduced the completed native table byte for byte. The discrepancy's cause remains unknown. No score tolerance or equality check was relaxed.

[Local ranker](../../../scripts/ledger-first/window_select.py) sums matching stem weights, using log((turns + 1)/(document frequency + 0.5)). Words common to both requests have quarter weight. Each stem uses its best occurrence with multiplier 1/(1 + token distance/8), reduced to a quarter when another date is closer. The flat ablation removes both position effects. Five-slot ties retain native order. Full-bank ties retain extraction order, and zero support yields no full-bank pick. [Choices](results/picks.csv) · [Hit records](results/hits.csv)

[Joint ranker](../../../scripts/ledger-first/window_joint.py) uses the cached structured question and [deterministic split](../../../scripts/ledger-first/endpoint_refs.py) of the original. New terms have half weight. Shared terms are recomputed after union. If two positive winners refer to the same mention, keep the higher total score across the two possible substitutions. Distinctness concerns mentions only. [Joint choices](results/joint.csv)

## Checks

[Initial scoring](../../../scripts/ledger-first/window_score.py) and [follow-up scoring](../../../scripts/ledger-first/window_joint_score.py) join labels only after validating hashes. Intervals resample conversations with replacement 10,000 times, seed 20261218, no multiplicity adjustment. Missing years do not veto a compatible day. A full date requires an explicit valid year. The [overlay test](../../../scripts/beam-full/test_temporal_overlay.py) checks three corrections and 1,997 unchanged probes. Both views share source annotations. Existing duration predictions stay frozen.

[Control replay](../../../scripts/ledger-first/window_controls.py) reruns the fictional peer policy, including variants. [Lean](../../../evidence/identity/ParallelSearch.lean) checks that the 1,200 already selected lists repack under budget and retain their IDs. It does not prove the order optimal. Also checked 1,708 precision decisions and 78 report intersections. The [tests](../../../scripts/ledger-first/test_window_budget.py) compare joint assignment against exhaustive search for 729 small score combinations. No theorem about language understanding follows.

Jiale Han et al., [RAG Meets Temporal Graphs, v1, Table VII and discussion, p. 10](https://arxiv.org/pdf/2510.13590v1#page=10), accessed 19 December 2026, separate temporal retrieval from ranking on financial QA. Their setting motivates measuring candidate loss separately. It does not validate our date score or imply the same benefit on BEAM.

## Replay

With the prior private field cache, plugin export, BEAM snapshots and dependencies available, run on macOS arm64 with Python 3.12.16, NumPy 2.5.5, Go 1.27.4, system Clang and Lean 4.23.0. The [driver](../../../scripts/ledger-first/replay-window.sh) takes absolute paths and a fresh output directory. No external model endpoint is needed.

```sh
export SCRATCH_ROOT CC=/usr/bin/clang CXX=/usr/bin/clang++
bash scripts/ledger-first/replay-window.sh "$NEW" "$NORNIC_CHECKOUT" "$ACTIVITY_CACHE" "$DIALS"
```
