# AI-generated methods · Evidence completion

Codex · 20 December 2026 · Local retrieval replay · Independent review pending

## Scope

[Findings](README.md) · [First plan](plan.md) · [Switch](routing-plan.md) · [Reply follow-up](replies/plan.md). The latter two are exploratory and used prior outcomes when choosing policies. All 100 conversations across 100K, 500K, 1M and 10M were used before. No claim of held-out generalization. No paid calls, model inference or changes to a manuscript.

Reuse the [dated-discussion inputs](../temporal-session-gap/README.md), [two-speaker selections](../temporal-guided-events/methods.md), [BEAM provenance, versions and license](../beam-full/methods.md) and [BGE-M3 settings](../beam-m3/methods.md). The three corrected duration rubrics changed no reported aggregate. Abstention has no source target here. Across 2,000 questions, 1,444 cite identifiable user reports alone, 289 include assistant sources, and 267 lack usable unique targets. Keep all cases. The ordering diagnostic uses 200 questions, with 1,536 event targets in either version. No generated answers or official grades.

## Attention setting

AttentionIndex and the optional title/body attention vote were off throughout this study. All 2,000 blind seed lists matched the stored porter-hybrid-24 order from the [BGE-M3 run](../beam-m3/methods.md). The [matrix loader](../../../scripts/ledger-first/window_pack.py) reads cached BGE-M3 vectors. A prior attention study supplies file checksums only. The [ranker](../../../scripts/ledger-first/source_inventory.py) combines term overlap, dense rank and neighboring reports. The [probe](../../../evidence/ledgerprobe/main.go) requires explicit requests to create, train and use the attention index. This experiment sends none. Matching a discussion opening uses ordinary weighted term overlap. The distinction concerns the experimental retrieval mechanisms, not the internal architecture of the embedding model.

## Retrieval

[Graph construction](../../../scripts/ledger-first/session_gap.py) reproduces each prior selection, including blind ranks and NornicDB discussion blocks, before [choosing completions](../../../scripts/ledger-first/intact.py). Reuse the conversation vectors. Rank keywords by inverse report frequency. Preserve first-page spans, then pay only for added text when completing a fragment under its original handle. Each page allows 192 reports and 16,000 characters including handles. Selecting a previously seen report consumes a second-page position. No labels enter the ranking. The [sealed packets](seal.csv) contain private addresses and stay local. This table stores their hashes.

The [scorer](../../../scripts/ledger-first/intact_score.py) checks original and corrected evidence terms, independently reproducing the control and dated outcomes. Strict matching requires two terms and at least half of target terms within an assertion for each required source in one citation option. Citation groups are used at most once. Rotated references use the two-term control. The main intact measure only requires one unclipped assertion from each cited report. Report sequence does not establish event time.

[Question routing](../../../scripts/ledger-first/intact_route.py) checks the earlier question-only decisions, chooses one packet and uses the prior sealed two-speaker measurements when that packet is selected. Eligibility and event targets are identical between versions. The switch changes multiple factors together. Compare against both always-on policies. Paired percentile intervals resample conversations within each length 10,000 times with NumPy seed 20261220. Recompute each rate using the sampled eligible question count. The ordering analysis averages per question. Intervals are descriptive without adjustment for multiple comparisons.

## Reply audit

The [diagnostic](../../../scripts/ledger-first/intact_audit.py) uses citation labels only after sealing, in the order of missing user, unusable reply, missing parent, insufficient space even for the shortest possible excerpts, and actual allocation. First gaps need not be the only cause. Shortest possible text is an optimistic bound.

The [follow-up](../../../scripts/ledger-first/intact_replies.py) rechecks HAS_REPLY edges in temporary NornicDB graphs. It retains up to 24,000 characters of previously chosen user evidence and an 8,000-character reply ceiling including speaker and parent attribution. The candidate spans are 25–420 characters under a punctuation-based splitter. They can be fragments of a grammatical sentence. The short variant permits substitution with no matched question terms when none were present originally. The conservative variant forbids that case and preserves shared parent terms. New excerpts need a question match and a visible parent. Neither policy uses the case key.

Check [packet hashes](replies/seal.csv) before [scoring](../../../scripts/ledger-first/intact_reply_score.py). For every mixed question, remove question terms from the rubric vocabulary and intersect with all text in cited replies. Divide the number of these terms in displayed excerpts from those replies by the total available. Eight questions had empty denominators. The other 281 are paired across all arms. This test cannot establish entailment, speaker reliability or factual truth.

## Formal limits and reproduction

[Lean](../../../evidence/identity/Intact.lean) models feasibility as existence of a history satisfying every selected constraint. With the same registry, cutoff and history universe, fewer constraints cannot remove a feasible identity. Two feasible identities preclude uniqueness on every subset. An intermediate set preserves the full candidate set when the smaller one already does. A unique identity persists under consistent additions. Separate arithmetic proves the incremental charge for completing one excerpt. None of these statements proves the extractor, graph builder or scoring implementation. The [fictional fixture](../temporal-agreement/routes-plan.md) uses hard constraints and the stored classifications. Adding new registry evidence or correcting an earlier claim can change the assumptions.

Starting orneryd/hug-mun commit [93393c9](https://github.com/orneryd/hug-mun/tree/93393c93c95352c28695e62e1f68da84c568844c) and [orneryd/NornicDB 0a3ac8c89](https://github.com/orneryd/NornicDB/tree/0a3ac8c898bf44101937263479975e502bdafe1d). Apple Silicon, Go 1.27.4, Lean 4.23.0 and the preceding study's Python environment. No production writes or listeners. These queries exercise local graph constraints, with selection in Python. The optional guided pair selector was not used.

Set SCRATCH_ROOT to the private prior input root. Run [the main replay](../../../scripts/ledger-first/replay-intact.sh) with the clean database checkout and a new output path, both absolute. Run [the reply replay](../../../scripts/ledger-first/replay-intact-replies.sh) with that output path. The first development attempt for the reply arm stopped on a missing loader import before writing packets. The corrected script restarted from the beginning. A negative test also exposed an unhelpful missing-link exception. That path now rejects the missing link explicitly.

## Primary reading

Accessed 20 December 2026. Heinrich von Helmolt, [Substrate Before Synthesis, v1, figure 3 and p. 10](https://arxiv.org/pdf/2612.28614v1#page=10), separates retrieval completeness from reader accuracy on a different benchmark and cautions against a causal interpretation. Chenyu Zhou et al., [DynaKRAG, v4, p. 3](https://arxiv.org/pdf/2607.06507v4#page=3), discuss evidence diagnosis and compression. We test deterministic excerpt selection. Chi-Jen Wu and Jerry Chun-Wei Lin, [Retrieval-Augmented Memory Is Not Enough, v1, p. 9](https://arxiv.org/pdf/2612.28115v1#page=9), describe gaps in evidence about retractions. The subset result above concerns consistent additions only.

Both replays reproduced the saved tables and packet digests. The main run checked 100 window traces and 10,000 decoded span lists in Lean 4.23.0. All five theorem declarations passed the axiom audit. The reply check independently recomputed parent visibility and character charges for 6,000 packets. The focused Python run passed 68 tests. The subsequent source audit checked seed equality using the following expression on every blind question and corresponding archived ranking in the same order.

```python
assert record["ranks"] == source["porter-hybrid-24"]
```
