# AI-generated methods · Statement ranking and evidence withdrawal

Codex · 20 December 2026 · Independent review pending · [Results](README.md)

## Source and design

Start from Hug-Mun [f1fd922](https://github.com/orneryd/hug-mun/tree/f1fd922370a31920ca72d7741bf8273433d10c3d). Reuse the [BEAM data, license and splits](../beam-full/methods.md), [parsed inputs](../claim-paths/inputs.csv), [four-link ranks](../claim-paths/rrf/seal.csv), [graph configuration](../claim-paths/methods.md), [earlier packet and citation rules](../find-prior/methods.md) and [fictional route assumptions](../temporal-agreement/routes-plan.md). The NornicDB tree combines [guided retrieval](https://github.com/orneryd/NornicDB/blob/0a3ac8c898bf44101937263479975e502bdafe1d/pkg/cypher/guided_traversal.go) and [projected relationship links](https://github.com/orneryd/NornicDB/blob/945b20ea038443bd62f28c40326e2897bf10c70a/pkg/edgelink/link.go). AttentionIndex and field voting stayed off.

Brahim Touayouch, Mirette Moawad and Dmitry Akulov, [SABET-QA: Slot-Aware Bidirectional Multi-Hop Reasoning for Temporal Knowledge Graph Question Answering](https://arxiv.org/pdf/2608.20083v2#page=8), v2, abstract and §6, accessed 20 December 2026. Their discussion of refining both ends and combining latent reasoning with explicit retrieval motivated testing endpoint-specific passages. Our approach uses frozen vectors and explicit candidate edges. It does not reproduce their trained model.

## What varied

[Collector](../../../scripts/statement-rank/collect_statements.py) checks each rank file and the parse cache before opening a [fresh NornicDB per view](../../../scripts/find-prior/main.go). The earlier graph was scoped to a question. This experiment creates one node for each end of each nominated link. The same report can supply multiple nodes with different texts. This also changes pool size and rank competition relative to the earlier graph, so use the new report view for the matched comparison.

[Endpoint selection](../../../scripts/statement-rank/statement.py) keeps each full-report BGE-M3 vector and the original query vector. Each link uses two ASSERTS relationships and one directed CANDIDATE projection, checked with the edge-link reader. The query asks for a jointly scored guided path as of the final report cutoff. The synthetic clock orders receipts, never event times.

| View | Text shown at each end | Column in reused scorer |
|---|---|---|
| Report | Up to 2,200 user characters | Recent |
| Stored | Original compatible clause bounds used for nomination | Destination |
| Sentence | Sentences enclosing a newly selected compatible clause pair | Joint |

All three use joint guided scoring. Reused column names are only for transporting the three predictions. Stored bounds can enclose intervening tokens. Query selection requires eligibility under the [same clause tests](../../../scripts/claim-paths/linkage.py). Favor term coverage across both clauses and coverage at the weaker end, then common matches, sentence context, clause affinity and shorter combined text. A shared noun and compatible fields are search hints. A link never grants authority to amend a record.

[5,996 of 6,000 queries](paths.csv) returned a checked leading pair. Four missing paths all occurred for stored clauses outside the knowledge-update category. Use ordinary ranks on those misses in the packet and pair comparison. Excerpt-only measurements count no passage for an empty path. Append unused ordinary candidates behind the leading pair. Score after sealing [ranks](seal.csv) and [packet changes](changes.csv).

[Post-seal readout](../../../scripts/statement-rank/readout.py) applies both reference views. The [excerpt measurement](excerpt-counts.csv) uses the same target terms as the previous packet study and counts matches only from cited user turns. Expanded text is the original user prefix up to 2,200 characters, not a regenerated passage. Mean text length excludes handles here. This is separate from the 32,000-character packet limit, which includes handles and line breaks. Digit terms are tokens satisfying Python isdigit after normalization. We did not compare numeric magnitudes. Per-question means cover 1,356 measurable cases, including 179 updates. The matched source-pair comparison uses 180 updates in 99 reused conversations, with 10,000 paired bootstrap draws by conversation within length and seed 20261220. Treat all intervals as descriptive.

## Fictional reports

[Vehicle replay](../../../scripts/statement-rank/witness_statements.py) uses the previous 18 independent reports, exact target text queries, masked uncertain plate readings, initial registry, travel feasibility, 16,000-character ceiling and no later registry sightings. The incident solver assumes zero mismatches on known plate characters. NornicDB computes impossible travel pairs. Python enumerates feasible assignments. The solver identifies which later report narrowed each candidate set. Guided retrieval over those links supplies the paired control. All decisions at receipt and final cutoff matched the prior fixture.

[Shortest explanation test](../../../scripts/statement-rank/supports.py) checks whether a retrieved pair suffices and computes the smallest additional report sets yielding the full decision. The first stored group uses the existing input enumeration. [Longer alternatives](../../../scripts/statement-rank/alternatives.py) remove unnecessary premises greedily, then branch on omitting each member of the resulting group. Any distinct inclusion-minimal explanation must omit at least one member. Store each distinct group once. A group can be empty if the target and fixed registry alone suffice.

[Embedded projection](../../../scripts/statement-rank/bundle.go) creates a REPORT relationship per observation and an EXPLANATION relationship per group. SUPPORTED_BY joins the target claim to a group. REQUIRES joins it to each premise. Alternatives are disjunctive and members are conjunctive. Each isolated memory store loses zero, one or two REPORT edges. The edge-link reader checks remaining targets. A group survives only if the distinct visible member count equals its original size. This assumes immutable membership, unique IDs and no inserted replacements during the test. No permanent source record was removed.

The graph supplies surviving group IDs. The harness retains the corresponding original vehicle choice outside the graph and compares against recomputation over the remaining reports. It then checks the hidden fixture key. The [withdrawals](withdrawals.csv) and [additional tests](survivors.csv) use all remaining targets in every removal set. Solver, inputs and secret key are shared across tests. Matching recomputation is a consistency check. This is not an independent accuracy benchmark.

[Lean proofs](../../../evidence/identity/SupportGroups.lean) establish finite minimal support existence, completeness and soundness of retained decisions under withdrawals, their equivalence to checking remaining evidence under monotonicity, loss of a group missing a premise and a shortest-only counterexample. They assume all minimal groups are present and premises have a fixed order. The proofs do not certify the enumeration or database implementation. This rule applies to consistent subsets of an existing history. A new conflicting report, changed assumptions or substitution of a different claim requires re-evaluation. The number of groups can grow exponentially. No production cost or concurrency claim follows.

## Run and verify

Use the prior [scratch layout](../claim-paths/methods.md), including the find-prior run with its Go module replacement file and compiled probes and the claim-paths run with its sealed RRF ranks and parser output. macOS 26.5.1 arm64, Go 1.27.4, Python 3.12.16, PyArrow 26.0.1, NumPy 2.5.5 and Lean 4.23.0. No new LLM or embedding calls. Use absolute paths and an unused output directory.

```sh
bash scripts/statement-rank/replay.sh "$SCRATCH_ROOT" "$FIND_PRIOR" "$CLAIM_PATHS" "$NEW_OUTPUT"
```

Append `police` to reproduce only the graph controls, withdrawal sweep, proofs and checks. The [tests](../../../scripts/statement-rank/test_statements.py) enumerate all 168 monotone rules on four inputs and compare all remaining subsets. [Go tests](../../../scripts/statement-rank/bundle_test.go) cover alternatives, missing dependencies and repeated members. The first police export reused a report field name and validation stopped. The corrected export separates the queried report ID and the report-view prediction. Fresh replay reproduced the police and withdrawal tables. The first 40 BEAM questions reproduced all three views byte for byte. No second complete BEAM run was made.
