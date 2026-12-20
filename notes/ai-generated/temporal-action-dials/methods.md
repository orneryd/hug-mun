# AI-generated methods · Search by action

Codex · 20 December 2026 · Reused development data · Independent review pending

## Inputs

Start at orneryd/hug-mun [801cff3](https://github.com/orneryd/hug-mun/tree/801cff30ff9b61a64e3099dd6d2ffa6b2fa0dc04). See the [previous methods](../temporal-source-inventory/methods.md) for NornicDB revisions, graph validation, embeddings, CPU and model settings. [BEAM sources, licenses and evaluation](../beam-full/methods.md) · [Luna drafts and BGE-M3](../beam-m3/methods.md) · [Local model hashes](../model-matrix/methods.md) · [Fictional scenario](../temporal-agreement/routes-plan.md). A private library search supplied no additional claims used here.

[Plan](plan.md) · [Driver and input lock](https://github.com/orneryd/hug-mun/tree/dc3e3ff37e74363dd0187935654fd46dbc000d3c/scripts/ledger-first) · [Graph extension](extension.md) · [Time bands](windows.md) · [Additional scoring code](https://github.com/orneryd/hug-mun/tree/5d566b4394874c85b206e7d89b92b0cf77f88caf/scripts/ledger-first). The initial retrieval used previously exported graphs while the fresh rebuild ran. Offline verification uses the fresh graphs. Both must match the frozen hashes for all 100 conversations and the fictional case. NornicDB stores report epochs, NEXT_REPORT edges and individual spans. The [loader](../../../scripts/ledger-first/span_graph.py) checks the exported chain. Ranking and excerpt selection run in Python. Sequence denotes report order. It supplies no proof of when events occurred.

## Retrieval

[Action searches](../../../scripts/ledger-first/action_dials.py) use the combined draft layout from the [earlier lock](../temporal-source-inventory/peak-lock.csv). Preserve up to 96 top combined messages including the original hybrid seeds. Split the question on punctuation and selected connectors. Deduplicate clause and draft-line term sets of at least two stems. These sets are candidate actions. The rule can split one action or combine several. Prior first-pass draft lines are available for 234 automatically routed questions. Each evidence pass allows 16,000 characters, at most 32,000 across two passes, including handles.

Each independent search requires two overlapping terms in a report. Rank by summed inverse document frequency divided by the square root of eight plus report vocabulary size. For linked retrieval add half the highest neighboring score from a different search where neighboring BGE-M3 similarity is at least 0.55 and a shared stem has inverse document frequency at least ln(10). This is weak evidence of a common topic. No identity is verified. Iterate rankings one depth at a time, remove duplicate reports, then refill unused slots from the original ranking. Use at most 192 reports. Preserve the earlier layout if fewer than two searches can be formed. The reserve variant gives priority to opening one assertion sharing two terms from each search where space allows.

[Time bands](../../../scripts/ledger-first/action_spread.py) reorder each list by occurrence count within twelve equal-count regions of the report chain. These are discussion positions, not calendar units. Sorting is stable within rounds. The balanced excerpt rule gives shorter preferred assertions first use of an equal share of the remaining character budget after handles. It redistributes spare space. The factorial comparison retains the overlap rule and the same source offsets.

## Measurement

[Scoring](../../../scripts/ledger-first/action_score.py) reuses the [source inventory measures](../../../scripts/ledger-first/inventory_score.py) and asserts the previous baseline row by row. The two versions share all questions and ordering targets. Exactly three rubric entries differ elsewhere. The coverage measures agreed in both versions. All 2,000 questions remain in the outputs. Citation coverage requires usable references on 1,444. The strict ordering check uses one-to-one assignment and at least two shared stems covering half the reference vocabulary at the required cited user sources. The unrelated control uses rotated targets and the looser two-term rule. The [165-item follow-up](../../../scripts/ledger-first/action_reach.py) instead fixes item and source indices where counts agree. This correspondence is an assumption. Reachable means the full earlier candidate set plus all independent matches before truncation. This is an optimistic ceiling. A source can match the words while describing a different event.

The [paired intervals](../../../scripts/ledger-first/layout_audit.py) use 10,000 conversation resamples within length, seed 20261220. The unit of the mean is one ordering question. The pooled event count instead weights longer lists more. Intervals are descriptive with multiple comparisons and repeated development use. The [reader](../../../scripts/ledger-first/inventory_reader.py) retains the earlier prompts, seed, greedy decoding, disabled thinking and token ceilings. Four earlier questions plus four digest-selected questions use the two known ordering positions per conversation for evaluation sampling only. Model calls use local llama.cpp. Identical prompts reuse responses. Gemma makes the alignment decisions and separately scores rubric items. The upstream reporting function uses normalized Kendall tau-b. No official judging or paid requests.

Fiction uses [as-of trip consensus](../../../scripts/ledger-first/layout_reports.py) and [visibility checks](../../../scripts/ledger-first/inventory_reports.py) from the previous study. All visible reports fit each allowance. Exclude the target and two relays as candidates. Apply the separate searches to target assertions. Neighbor similarity here uses normalized word overlap. In the score files words and neighbor denote direct and linked rotation. Filtered only considers lexical entrants. Union adds all remaining unanimous candidates, using receipt order and report ID for ties. There are 18 direct reports in one dependent scenario.

## Reproduction

Run with the earlier study's private inputs, exact models and pinned software. The cached replay does not call a model. Transcripts, weights and raw answer text stay private.

```sh
export SCRATCH_ROOT="$private"
bash scripts/ledger-first/replay-report-spans.sh "$baseline" "$db"
bash scripts/ledger-first/replay-source-inventory.sh "$baseline" "$packets" "$repeat" "$inventory_cache" "$inventory"
bash scripts/ledger-first/replay-action-dials.sh "$baseline" "$packets" "$repeat" "$inventory" "$action_cache" "$new"
```

[Lean proofs](../../../evidence/identity/ActionDials.lean) cover the size limit, provenance in the offered stream, exclusion of previously seen messages, no duplicates and preservation of the first offer with a positive allowance. The [checker](../../../evidence/identity/ActionDialsMain.lean) replays the merge and compares the protected prefix. [Existing source checks](../../../evidence/identity/SourceInventory.lean) validate addresses, costs and eligibility given Python inputs. These checks do not prove semantic relevance, trip model accuracy, or that the Python implementation always refines the formal model.

## Verification

Fresh ingestion, prior-study regression replay and both graph checks passed. Qwen generated 14 distinct answers for 16 requests. Gemma made 736 distinct decisions for 791 invocations. The two 100K pairs reused identical inputs within each pair. The offline replay initially stopped because the local judge was still writing decisions. After it finished and both servers stopped, we reran the answer and judgment replay and compared all 33 CSVs byte for byte. No new inference was used for verification.

Five new Lean theorems and eight existing ones passed the axiom checks after correcting the recursive proof and checker order. Execution checked 8,000 merge traces, 16,000 evidence packets including the repeated linked control, and four sets of 36 witness choices. The 35 focused Python tests passed. No NornicDB product or manuscript change, release qualification, independent human review or full answer rerun.
