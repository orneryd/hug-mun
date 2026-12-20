# AI-generated methods · Joint assignment

Codex · 20 December 2026 · Reused BEAM and synthetic data · Independent review pending

[Plan](plan.md) dfe2ed1 · [Menu](menu-plan.md) b0cec0b · [Allocation](allocation-plan.md) 6c4ae9d · [Locked choices](seal.csv) and [packets](pack-seal.csv) 807f458 · [Citation diagnostic](citation-plan.md) 34010cb · [Fragment follow-up](fragment-plan.md) cc83233 · [Locked fragments](fragment-seal.csv) d656927 · [Implementation](https://github.com/orneryd/hug-mun/tree/7217ed2/scripts/ledger-first)

## Data boundary

Start with the [earlier alignment study at aa839e2](https://github.com/orneryd/hug-mun/tree/aa839e2c4c2276b5cd5e5e89ebc24f6e19ac217a/notes/ai-generated/temporal-pair-alignment), its [model, data, evaluator hashes and prior controls](../temporal-pair-alignment/methods.md), [BEAM inputs and licenses](../beam-full/methods.md) and [question routing](../temporal-timeline-axes/methods.md). Rebuild the isolated integrated NornicDB checkout 5a7aa4515ecc3bbd43dce1528bb808593ad642ab and the 100 conversation graphs. The initial search and Luna drafts are warm. No new Luna or Qwen inference, paid calls or updates to the original grades. The 2,000-question control replay includes prior retrieval across ten abilities and three separately reviewed temporal changes. Both rubric views have identical ordered events. This trial assesses the same 200 ordering answers in each view. It does not regrade the remaining 1,800.

## Evidence choices

[Graph projection](../../../scripts/ledger-first/joint_assignment_graph.py) consumes 234 question-routed cases before exposure to reference metadata. Each line has at most three candidate assertions from different turns. The earlier blind lexical search requires two content words and scores overlap using inverse document frequency with length normalization. Reconstruct the exact excerpt cap of the Qwen input. The 19 single-line cases had no Qwen call. They use a 200-character assertion cap. Retain their abstentions. The other 215 cases reuse the earlier model outputs including failed selections. Each original request must fit 16,000 characters.

A fresh NornicDB per conversation stores each assertion once with a node key, source position and body. A temporal epoch constraint protects the assertion key. POSSIBLE relationships carry rank and score. Query halfway and at the last indexed user turn, check every returned candidate and score against the eligible source list, and require exact reconstruction at the final cutoff. The midpoint is an availability check. The already generated answer cannot be used to claim a historical prediction.

Compare independent best, Qwen, first unused and joint per assertion or per turn. Joint maximizes the number assigned, then the sum of each chosen score divided by that line’s strongest candidate score. A zero maximum gives zero secondary weight. The same candidate can support more than one real event. Distinctness is an experiment. The full menu preserves alternatives. It cannot assert that any option is true.

[Allocation](../../../scripts/ledger-first/joint_assignment_pack.py) retains the expanded turn sets. Give each selected turn up to 160 body characters around the proposed assertion. Shorten other excerpts only when necessary. A second [bounded selector](../../../scripts/ledger-first/joint_assignment_fragment.py) changes the text within the original per-turn character allowance. Count each distinct term shared with the question or draft once, weighted by 100 plus 100 times local inverse document frequency rounded to an integer. Add 100 per complete assertion. Replace only with a higher-scoring contiguous passage. Preserve the compact source address, check exact offsets and count separators. Both experiments verify the same turn sets and the 16,000-character maximum per pass. Actual lengths may differ. The complete fictional reports fit and remain unchanged.

## Coverage diagnostics

[Source scoring](../../../scripts/ledger-first/joint_assignment_score.py) requires one cited alternative per group, including all occurrences of a repeated identifier. A complete question has a hit for every group. A stronger check requires two shared content words in one excerpt at every required occurrence. Pair order uses source position. This is not necessarily occurrence time. One [previously documented placeholder](../temporal-action-windows/unmapped.csv) makes perfect source-group coverage impossible on these labels. The official task assesses the generated timeline separately.

The [diagnostic](../../../scripts/ledger-first/joint_assignment_citations.py) permits one group per rubric item and one item per group. With all labels exposed for scoring only, compute the largest possible pairing under the word rule. Group exclusivity does not imply independent witnesses. Compare like-for-like assignment within each stage. The stricter rule removes common instruction prefixes and requires at least half the remaining unique terms and at least two terms. On 92 questions group counts differ from event counts, so do not interpret parallel list indices. A second control rotates reference lists by two positions in sorted conversation order, retaining their actual lengths. The larger text views are diagnostic only. They never reached an answering model.

## Evaluator sensitivity

The [local matrix builder](../../../scripts/ledger-first/joint_assignment_pairs.py) uses the original lines, including list prefixes, on every target and corresponding line from the rotated control. Use the exact [BEAM prompt and first-match procedure](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/compute_metrics.py#L105-L162) by Mohammad Tavakoli et al., revision b2da22eac88bb0874c64665f13457eb99835774a, accessed 20 December 2026. Load the prior Gemma cache by complete request digest. Fill missing decisions on loopback with the same verified Gemma 4 26B A4B checkpoint, llama.cpp 620d2225c, eight slots of 2,048 tokens, disabled thinking, temperature zero, seed 20261220, eight output tokens maximum and YES or NO grammar. Rebuild all prior decision paths before comparing. The rotated one-to-one control differs from the earlier independent any-line check.

[Assignment](../../../scripts/ledger-first/joint_assignment.py) uses SciPy 1.18.1 linear assignment with optional unmatched lines. A permitted edge is worth one more than the line count plus a quality bonus between zero and one. Thus one more match dominates all possible quality changes. For [evaluator diagnostics](../../../scripts/ledger-first/joint_assignment_judge.py), use intersection over union of content terms and sort endpoints by text digest to break ties without targeting reference order. Reverse changes the order of reference inspection only. Keep the original answer order and reference order when computing normalized tau. Removing a chosen pair and finding a smaller maximum identifies an indispensable pair under this binary judgment graph. The edges can still be false.

[Lean 4.23.0](../../../evidence/identity/JointAssignment.lean) checks membership, distinct endpoints, a covering set of vertices of matching size, the resulting maximum bound and a deletion criterion. The [runner](../../../evidence/identity/JointAssignmentMain.lean) checks certificates for every joint solution and every deletion subproblem. Python constructs the graphs and deletions. Secondary weights, graph completeness, real-world meaning and database behavior are outside the proof. Exhaustive unit tests cover all 512 three-by-three unweighted incidence patterns with deterministic secondary weights.

## Uncertainty and replication

Report aggregate counts and within-question rates separately. Paired percentile intervals resample conversations 10,000 times with seed 20261218. Rotated controls reuse donor conversations across clusters. Their intervals are descriptive. No adjustment for multiple exploratory comparisons. The [fictional data](../temporal-agreement/routes-plan.md) form one dependent case. At receipt use only available reports and anchors. At final review use all anchors. Rejecting histories that repeat a vehicle at the same minute is a deliberately risky control. It cannot create new observations.

Python 3.12.16, NumPy 2.5.5, SciPy 1.18.1, PyArrow 26.0.1, HTTPX 0.29.0, macOS arm64. Use private inputs and absolute replay paths from the [preceding study](../temporal-pair-alignment/methods.md). The [offline replay](../../../scripts/ledger-first/replay-joint-assignment.sh) rebuilds outputs and compares published tables. Only the optional matrix command needs a model server and the old private cache. Neither original passages nor model weights are published.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-joint-assignment.sh "$BASE" "$WINDOWS" "$AXES" "$LINES" "$PAIRS" "$NEW"
# Optional fresh calls for missing cells with the previous loopback server settings
python3 scripts/ledger-first/joint_assignment_pairs.py "$SCRATCH_ROOT" "$OLD_CACHE" "$PRIVATE_RUN"
```

## Verification record

The initial fragment check used derived packets in place of the original input. Development checks also exposed a stale row count and a missing packet load. The corrected comparison uses the original axes input and checks 3,400 source rows. The final offline replay passed 39 tests, checked four Lean theorems and validated 468 evidence and 1,120 grading certificates. It reproduced all 18 tables byte for byte. The prior pair replay passed separately. The 24,981 distinct prompts used 19,887 cached and 5,094 new local decisions. No paid inference.
