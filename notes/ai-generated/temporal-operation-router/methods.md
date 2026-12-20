# AI-generated methods · Operation routing

Codex · 20 December 2026 · Offline replay · Independent review pending

Base [orneryd/hug-mun bbc3310](https://github.com/orneryd/hug-mun/tree/bbc331091dfcb16c6a95e9ea834212afcf08f11b/notes/ai-generated/temporal-activity-instance). [Plan](plan.md) 1cf9aff and [predictions](seal.csv) 4939f7d. Exploratory [wider search and interval plan](extension-plan.md) ee345ae and [seal](extra-seal.csv) 1259dd5. Exploratory [compression plan](density-plan.md) 141d782 and [seal](dense-seal.csv) b4c9c4b. No held-out sample.

Jiale Han et al., [RAG Meets Temporal Graphs, v1, p. 5, §C.2](https://arxiv.org/pdf/2510.13590v1#page=5), accessed 20 December 2026, distinguish scope from reasoning type when synthesizing questions about earnings calls. We adapted the distinction to blind selection of a retrieval operation. Their passage supplies no estimate of this router’s accuracy.

## Inputs

Use the [BEAM snapshot and license](../beam-full/methods.md), [hashes](../temporal-attention-window/results/inventory.csv), [graph and retrieval settings](../temporal-event-requery/methods.md), [previous calendar policies](../temporal-activity-instance/methods.md) and [fictional controls](../temporal-agreement/routes-plan.md). Rebuilt previous outputs on the pinned research integration. Reused the [Qwen3.5 9B decisions](../temporal-assertion-choice/methods.md), Q4_K_M, temperature zero, seed 20261219, five output tokens per endpoint and no examples. Two prompts together fit 16,000 characters. No new model, embedding, external judging or paid calls.

## Source selection

The [router](../../../scripts/ledger-first/operation_router.py) reads question text only. It checks report time, sighting time, measurement difference, schedule deviation, calendar interval or duration, sequence and fallback in that order. This is a limited English pattern set. Benchmark position and category never select the packing policy. The separate numeric test reuses the existing temporal panel by position. Its reader always uses the previous uncut evidence, even on four temporal questions classified as sequence. These experiments therefore do not constitute a single end-to-end answer run.

[Window construction](../../../scripts/ledger-first/operation_router_pack.py) ranks each turn’s assertions by distinct overlapping stems. It allocates remaining characters across remaining messages and clips the best assertion to a contiguous whole-word span, then adds complete assertions with any spare space. The final order is report order. Each marker contains the user-turn ID and source offsets. All 2,000 questions use at most 16,000 characters per view including source pointers. Reading short excerpts alone can omit negation, qualifications or the action itself. Keep them out of factual promotion.

[Evaluation](../../../scripts/ledger-first/operation_router_score.py) uses the existing [source and ordering definitions](../../../scripts/ledger-first/span_score.py). The calendar proxy here requires distinct assertions, so the 116 is separate from the previous 123 that permitted different dates in one assertion. The matched intervals are paired conversation bootstrap percentiles, 10,000 draws with seed 20261218. Several comparisons use the same prompts. No adjustment for multiple comparisons.

[Expanded pools](../../../scripts/ledger-first/operation_router_more.py) keep each view’s first 192 turns, append new turns from the other retrieval and then rank remaining turns by summed inverse document frequency of overlapping stems. This changes the candidate sources and computation. [Compact pointers](../../../scripts/ledger-first/operation_router_dense.py) encode turn and character offset in base 36. The excerpt length determines its end. The first pass found an embedded line break. The replay maps those breaks to reserved visible characters and reverses the mapping before checking each exact source span. Collision or budget failure stops execution.

The denser variant changes word-window scores inside long excerpts. Each stem longer than two characters receives one point plus up to five from integer inverse document frequency and six for question overlap. Shorter excerpts retain the same ordering. [Evaluation](../../../scripts/ledger-first/operation_router_extra_score.py) compares aligned groups where one excerpt in each required source has at least two distinct rubric stems longer than two characters. No rubric wording enters retrieval. Raw texts and excerpts remain private.

## Temporal and numeric decisions

The [database trial](../../../scripts/ledger-first/operation_router_trial.py) indexes single, unambiguous day or week quantities recognized by the earlier [source rules](../../../scripts/ledger-first/quantity_rules.py). MEASURES preserves source offsets, quantity role and risk. Selection requires the requested operation, two overlapping terms after exclusions, agreement on the best value and no flagged winner. The earlier checked answer is retained on compatible questions unless a direct result contradicts it. These flags cannot establish semantic identity. Absolute differences of two numbers in a question are separately labeled proposals. The unit control requires a requested unit or an explicit time comparison. Two nonempty predictions were audited for number and unit in the first rubric item on each view. This is not an official grading rule.

The [calendar walker](../../../scripts/ledger-first/event_year_trial.py) exercises temporal.epoch, DATED and PRECEDES in isolated NornicDB graphs and compares absolute differences against direct subtraction. Across two candidate pairs per question and both views, 730 calendar scenarios produced 1,460 date links and 713 precedence edges. Each conditional result matches the earlier [date assumptions](../temporal-elapsed/methods.md). Numeric scoring compares original and corrected v1 on the same sealed predictions. Both 150 expanded and 121 narrow labels are included. A scoring path initially pointed to the wrong directory. Only the path changed before evaluation resumed.

For fictional reports, each pair compares the assignments available at each report’s receipt and at final review. The comparator tests receipt order as a proxy for actual observation order. It admits exact equality as a tie. The extension uses the previous 12-hour assumption and integer closed ranges for approximate clocks. Intersect with the possible delay before receipt. Compare disjoint ranges in Cypher and withhold on overlap except identical singleton times. A zero margin separately tests treating approximations as exact. The 37 pairs involving relays never qualify. The unchanged movement and vehicle tables were byte-checked against the prior replay. No independent real-world estimates follow from this fixture.

## Proof and reproduction

[Thirteen Lean theorems](../../../evidence/identity/OperationRouter.lean) cover quantity admission flags, relay exclusion, presence of both clocks, exact order, ties, reversal and the soundness of comparing ranges given the true times lie inside them. [Runtime comparison](../../../evidence/identity/OperationRouterMain.lean) checks 400 quantity gates, 1,520 clock gates and 1,088 interval decisions. Lean does not prove the text parser, selected margins, unit interpretation, retrieval, database implementation or final answers.

Use absolute private paths with the [previous replay](../temporal-activity-instance/methods.md) to prepare REPLAY, LINKS and INSTANCES. Python 3.12.16, macOS arm64, Lean 4.23.0. The [script](../../../scripts/ledger-first/replay-operation-router.sh) checks source and prediction seals and compares every study CSV.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-operation-router.sh "$REPLAY" "$LINKS" "$INSTANCES" "$NEW"
```
