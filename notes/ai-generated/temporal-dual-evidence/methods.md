# AI-generated methods · Separate retrieval paths

Codex · 19 December 2026 · Local reproduction on previously examined data · Independent review pending

[Plan](plan.md) 904e06a · [Seal](seal.csv) b2ea996 · [Packing plan](packing-plan.md) 340fdc0 · [User priority follow-up](user-plan.md) 4cf2b55. The last two are exploratory. The same conversation appears in multiple diagnostics. Intervals use 10,000 paired resamples of conversation IDs, seed 20261218, with no multiple-testing correction.

## Inputs and implementation

Start at [orneryd/hug-mun f3fd3b8](https://github.com/orneryd/hug-mun/tree/f3fd3b8b6624a452f495177afa98515eccfdbe69/notes/ai-generated/temporal-assertion-choice). Follow its [reproduction notes](../temporal-assertion-choice/methods.md) for private snapshot hashes, model checksum, software and licenses. See [BEAM inputs](../beam-full/methods.md), [frozen hybrid run](../beam-m3/methods.md) and [synthetic routes](../temporal-agreement/routes-plan.md). The raw documents, model weights and service logs stay private. No external model or paid judge.

Rebuild the temporary embedded database with the same NornicDB sources, local integration 5a7aa4515ecc3bbd43dce1528bb808593ad642ab. The replay checks package and module equality against 0c3099b9378c886e12ce375a9bdc92cfdc366f1d. The original inventory, graph, calendar and arc checksums repeated. The calendar stores civil days. The application walks the PRECEDES links returned by Cypher. Every computable duration must equal direct subtraction.

[dual_path.py](../../../scripts/ledger-first/dual_path.py) searches the two original windows per conversation independently. Each uses its own visible turns only. Use the same stem-weighted ranker separately on all statements and dated statements. Deduplicate the diagnostic union by assertion index. For a ranking hint, require the cached question action stem and another shared alphabetic term longer than two letters from the structured event. This is a loose proxy for a participant or object. It cannot establish identity. The date candidate may also occur on the identity list. A self-match contributes no independent evidence.

Suppress hints when a matching assertion is blocked or contains multiple dates, or when the matching candidates do not share a single distinct date tuple. An unknown year stays unknown. This examines only the two shortlists. A correction outside the lists can be missed. Python proposes the links. The probe writes and reads POSSIBLE_SUPPORT edges scoped by endpoint, checks the complete multiset and uses returned targets for a stable partition. The production database was untouched.

[Qwen inputs](choices.csv) follow the [example-free reader](../../../scripts/ledger-first/choice_reader.py). Four fresh serial local predictions, 396 temporal and 20 fictional exact-request reuses. Qwen3.5 9B Q4_K_M, llama.cpp, 8,192-token server context, thinking off, seed 20261219, temperature zero and a five-token cap. Both messages per request count toward the character limit across both endpoints. No invalid responses or retries. [Input sizes](sizes.csv). The [scorer](../../../scripts/ledger-first/dual_score.py) uses the frozen six-item sets for availability and the actual selected bank indices for outcomes. The two rubric views differ in three edits, with 1,997 other probes unchanged.

## Proof boundary

[DualEvidence.lean](../../../evidence/identity/DualEvidence.lean) proves stable partition preserves the multiset of IDs and membership. Accepted pairs use distinct original IDs, two eligible bank entries and their own day difference. Assumptions include a fixed bank and correctly supplied eligibility flags. Lean 4.23.0 recomputed all 400 orderings. The five [prior theorems](../../../evidence/identity/AssertionChoice.lean) were rechecked and their executable policy matched 400 selector pairs and 20 report decisions. The proof does not verify language interpretation, relevance, correction detection or the database engine.

## Source audit

[dual_pack.py](../../../scripts/ledger-first/dual_pack.py) reproduces the original evidence strings and matches the public rank IDs and lengths. Use identical ranks for all three policies. The original consumes ranked turns in order, up to 800 user characters and 270 reply characters each. Equal allocation redistributes unused space from shorter entries. User priority fills user prefixes in rank order, then shares leftover space across replies. All render chronologically and count headers and separators. Audit IDs use the conversation and one-based position in the original question list.

Only after packing, flatten source groups and require every distinct ID to resolve to a unique user turn. Even an empty group disqualifies a question. This is stricter than some category-specific evaluations. An assertion counts if its last character fits after splitting the entire stripped user message and it contains an alphanumeric character. Full coverage requires the whole stripped original user text. Report assistant characters separately. The two scoring views share identical input questions, so this diagnostic runs once. Police packing uses all reports visible by receipt or final cutoff as a stress check. It reuses the [original vehicle decisions](../temporal-origin-intersection/early/distinct.csv) separately from the single-report prompts.

## Offline replay

Use the prior private environment with an empty destination path. The script first repeats and checks the previous study, then rebuilds the graph and validates every published CSV for this study. Model responses are frozen. For fresh changed-prompt inference, run the infer step of dual_path.py after its graph step with the local server from the earlier methods. Keep any new predictions in separate scratch storage.

```sh
export SCRATCH_ROOT CC=/usr/bin/clang CXX=/usr/bin/clang++
bash scripts/ledger-first/replay-dual-path.sh "$NEW" "$NORNIC_CHECKOUT"
```
