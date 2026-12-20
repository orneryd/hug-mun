# AI-generated methods · When to apply a draft

Codex · 20 December 2026 · Development study · Independent review pending

## Sources and fixed inputs

Start at orneryd/hug-mun [cc1e592](https://github.com/orneryd/hug-mun/tree/cc1e592fc3c2ddea26d057f46df8aefb8c62dc87/notes/ai-generated/temporal-layout-reader). See [BEAM versions, license, hashes and evaluator](../beam-full/methods.md), [BGE-M3 and prior Luna answers](../beam-m3/methods.md), [assertion splitting and NornicDB constraints](../temporal-event-spans/methods.md), [prior retrieval and statement scores](../temporal-repeated-events/methods.md), [correction and model controls](../temporal-layout-reader/methods.md) and [fictional case](../temporal-agreement/routes-plan.md). Library searches did not supply additional claims used here. The [protocol](plan.md) and [ranking specification](ranking.md) precede the main retrieval analysis. See the [follow-up code and proofs](https://github.com/orneryd/hug-mun/tree/d3acb2e0492de726527975a4e754061a12310a24) and [initial implementation](https://github.com/orneryd/hug-mun/tree/ba13f8695f025d075e92bcbfdd7beb930b8f8747/scripts/ledger-first).

The [ingestion replay](../../../scripts/ledger-first/replay-report-spans.sh) created isolated NornicDB graphs on 5a7aa4515ecc3bbd43dce1528bb808593ad642ab after checking source parity against [0c3099b](https://github.com/orneryd/NornicDB/tree/0c3099b9378c886e12ce375a9bdc92cfdc366f1d/pkg). The [graph loader](../../../scripts/ledger-first/span_graph.py) imports all user messages, validates report epochs, reads NEXT_REPORT and CONTAINS edges and checks offsets. The Python ranking experiment uses this exported chain. Report order records discussion time. It never establishes when an action took place. The stored BGE-M3 vectors include the start of the user message and up to 240 characters of its reply. Evidence excerpts contain only user text. This is an offline conversation study with no live index changes.

## Ranking and budget

[Ten layouts](../../../scripts/ledger-first/source_inventory.py) share the same cap of 192 messages, 16,000 evidence characters per pass and source handles. The previously saved first pass is reused for draft variants. The question-first variants use only the second allowance. Both retain the top 24 or fewer original hybrid messages when computing fresh ranks. Rank fusion adds reciprocal ranks with offset 60 over positive lexical scores and BGE-M3 cosine rounded to six decimals. Lexical score sums inverse document frequencies of shared stems over the square root of eight plus the report’s vocabulary size.

The chain rule adds half the larger qualifying adjacent score from the original ranking once. The 0.55 similarity threshold comes from [the earlier episode heuristic](../../../scripts/beam-m3/arms.py). It is not trained on these results. Ties prefer earlier turns. No expansion can prove that two actions have the same identity. Temporal adjacency is a ranking hint.

[Allocation](../../../scripts/ledger-first/repeated_pack.py) reserves short excerpts, then spends the remaining space to reopen statements with relevant words at low character cost. Whole statements can enter after the reserved messages. The [exploratory follow-up](allocation-plan.md) uses [competing statements](../../../scripts/ledger-first/inventory_more.py) and the same cached draft lines on the 234 routed questions. A complete report with all its statements is used only for the uncapped diagnostic. The later [item-level audit](link-plan.md) uses citation groups in their supplied order on the 108 questions where counts agree. Equal counts do not establish correct alignment.

## What counts

The [offline scorer](../../../scripts/ledger-first/inventory_score.py) checks all 2,000 questions and exactly three edits to scoring criteria. Each layout must first match its [main lock](seal.csv), [allocation lock](more-lock.csv) or [assertion lock](peak-lock.csv). Complete means some text from every cited user message on 1,444 unambiguous questions. Whole requires one full statement per cited user message. Recovery averages the fraction of available reference terms retained, removing question terms and requiring at least one measurable term. The control draws terms from a different conversation on the same split, ability and position. Citation status, retained words and answer grades are different outcomes.

Pooled event support uses the previous [one-to-one source group matching rule](../../../scripts/ledger-first/joint_assignment_citations.py). Strict requires at least two shared stems and at least half the filtered reference vocabulary in one statement, for each source of a qualifying option. The less restrictive rule needs two shared stems. Rotated controls shift reference lists by two positions. These are opportunities for support. Paraphrases can fail and the wrong event can share words. The paired mean divides by each question’s number of expected events, so pooled counts and mean gains can differ. Intervals are descriptive percentile intervals from 10,000 paired cluster samples by conversation within length, seed 20261220. No correction for multiple comparisons.

## Exploratory expansion

The [item diagnostic](loss.csv) tests the first expansion that restores strict support for one of 175 items in neither layout. Clip restores the selected assertion in full. Statement includes every assertion in the selected turns. Message requires at least one different turn. These are uncapped diagnostics with the equal-index assumption. A missing turn can coexist with clipping in another source.

The [follow-up](peak-plan.md) adds two variants to the original eight. Both add the saved draft terms to the lexical query where available, keeping dense similarity unchanged. Expanded computes overlap on the whole report. Peak uses the maximum length-normalized score over individual assertions with the same document frequencies. Allocation in both variants uses the question and draft. [Code](../../../scripts/ledger-first/inventory_more.py) · [Frozen inputs](peak-lock.csv). The [fictional comparison](assertions/report-lock.csv) changes only the unit of lexical scoring. Its earlier word and neighbor method names refer to these new scores inside that subfolder.

## Model controls

[The separate audit](../../../scripts/ledger-first/inventory_audit.py) never supplies evidence to the reader. It mixes one reference at a time with a Luna answer from the previous event run. The earlier match flag is withheld. One unrelated control per question uses the first item of the next conversation at the same question position. These controls can differ in specificity from the unpaired items. A second Codex reading of 24 seeded cases was [frozen](review.csv) before inspecting Qwen decisions. This is an automated consistency check without human adjudication. S means one supporting line, M requires several, P is partial or inconsistent and X absent. [Audit uncertainty and item diagnostics](../../../scripts/ledger-first/inventory_gap.py).

[Local reader](../../../scripts/ledger-first/inventory_reader.py) uses the same four pilot ordering questions, comparing previous 192-message evidence in its earlier order, the same material in discussion order and the new chain in discussion order. Controls at width 384 retain their earlier outputs and their prompts were checked by hash. Both rubric versions share the same ordering targets. The pinned evaluator uses normalized Kendall tau after greedy alignment. Local Gemma judgments are exploratory. No official rerun.

[Prior model file provenance and SHA-256](../model-matrix/methods.md). Mac M2 Max, Python 3.12.16, Lean 4.23.0, Metal llama.cpp b11669-620d2225c on loopback port 19236. Greedy, thinking disabled, seed 20261220. Qwen3.5 9B Q4_K_M, one slot of 12,288 tokens, eight output tokens for audit choices, 1,100 for answers. Gemma 4 26B A4B IT UD-Q4_K_M, four 6,144-token slots, eight output tokens per pair and 640 per rubric item. Repeated requests use local digest caches. No paid calls.

## Fiction and formal checks

[The fictional run](../../../scripts/ledger-first/inventory_reports.py) keeps visible originals at each cutoff. Candidates exclude the queried report and two relays. The neighbor control uses normalized shared words over the remaining candidate sequence. Travel feasibility uses anchors, plausible time windows and road distances in addition to the text. The [trip projection and version checks](../../../scripts/ledger-first/pair_alignment_graph.py) rerun independently. No simulated observations enter the candidate set. Treat the case as one dependent scenario.

[Lean](../../../evidence/identity/SourceInventory.lean) proves the address check implies positive, ordered, disjoint spans without duplicates. It bounds handle cost and checks that the ranked eligibility rule returns an allowed choice or has no eligible alternative. [Executable checks](../../../evidence/identity/SourceInventoryMain.lean) recompute page costs up to 1,296 addresses and the first eligible report. For fixed natural ranks and a positive threshold, the maximum clears that threshold exactly when an individual statement does. This model assumes an ordering and does not check floating-point score calculation. Python checks provenance against graph text and constructs eligibility flags. No theorem proves the feasibility model, semantic correctness, Python or natural-language classification.

## Offline replay

Use existing private inputs and caches. No source text or model weights are distributed. The review column is a fixed evaluation input.

```sh
export SCRATCH_ROOT="$private"
bash scripts/ledger-first/replay-report-spans.sh "$baseline" "$db"
bash scripts/ledger-first/replay-source-inventory.sh "$baseline" "$packets" "$repeat" "$cache" "$new"
```

## Verification

Fresh ingestion replay passed on 100 BEAM conversations and the fictional case. The model runs collected 1,736 classification outputs, 12 answers and 473 distinct judge requests across 477 invocations. The offline replay regenerated all 30 result and input CSV files byte for byte from the private inputs and cached model decisions. The separate review file is fixed. This checks reproducibility with saved responses, excluding model rerun variance.

Eight Lean theorems passed the axiom check after fixing compilation errors in the checker and the threshold proof. Executable Lean checks passed on 20,000 evidence packets and two sets of 36 fictional decisions. Formatting and lint passed after corrections. All 29 focused tests passed across the source inventory, layout, repeated events and actor context modules. The repository verifier checked 90 archived files against their Git objects and ten research artifacts. There was no product change, NornicDB release verification, paid judging or independent human review.
