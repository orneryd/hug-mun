# AI-generated methods · Pair alignment and travel histories

Codex · 20 December 2026 · Reused development data · Independent review pending

[Plan](plan.md) 73f3b11 · [Length diagnostic](diagnostic.md) 9301af8 · [Fictional predictions](seal.csv) 70ca222 · [Database check](projection.md) c5ca4b2 · [Pair competition](competition.md) 1623173

## What the judge received

Rebuild [line evidence at 082a699](https://github.com/orneryd/hug-mun/tree/082a69971e6db46a4ea0db354e4848c25cbdafb5/notes/ai-generated/temporal-line-evidence), including the [input pins, source constraints and warm retrieval](../temporal-line-evidence/methods.md), [BEAM snapshot](../beam-full/methods.md), [historical answers](../beam-m3/methods.md), 100 isolated conversation scopes, 2,000 question controls and both rubric versions. The upstream questions and reference lists agree across both versions for all 200 ordering questions. Three corrections concern temporal reasoning. This replay compares already generated drafts. No training, new answer generation or paid calls.

The source transformation used the same indexed assertions, example-free Qwen selections, qualification filter and spaCy parser as [before](../temporal-line-evidence/README.md). One provisional quotation can be added to a parent line, and repeated on each child after splitting. The locked views preserve parent order. Keep 16,000 characters per pass. This is a character cap, not a token count. No labels are used to generate or revise lines. The evaluator sees labels only after the views are locked.

Mohammad Tavakoli et al., [BEAM, evaluator revision b2da22e, equivalence and alignment](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/compute_metrics.py#L105-L162) and [ordering score](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/compute_metrics.py#L270-L308), accessed 20 December 2026. [Pinned loader](../../../scripts/beam-full/judge.py) checks the upstream files. For each output line the first accepted unused reference wins. An accepted reference leaves the pool. Recall and precision are per-question fractions averaged over questions. Count perfect only for exactly the full reference sequence. Report normalized Kendall tau-b separately. Unmatched lines contribute to the rank union and missing items share a bottom rank. Rubric grading of the full text is outside this experiment.

[Local evaluator](../../../scripts/ledger-first/pair_alignment.py) uses the upstream two-message prompt unchanged, [Gemma 4 26B A4B IT UD-Q4_K_M model and checksum](../model-matrix/methods.md), llama.cpp 620d2225c, seed 20261220, temperature zero, thinking disabled and a YES or NO grammar with at most eight output tokens. Eight slots run different questions. The inputs are unbatched within a question. Raw, cleaned draft, context, split and both run in this order. Inputs are keyed by a hash of the complete request. The server was stopped after 232 recorded decisions due to memory pressure and restarted with the extra RAM cache off. Interrupted requests resumed from the same disk cache. Generation may vary with batching. The 672 repeat probes reuse identical decisions from this run and compare to the prior single-slot calibration. They are not independent repetitions within this run.

The other-conversation check rotates raw drafts by two questions in sorted order. Every target is tested independently until a yes or exhaustion. Count a match within the first k available lines using all 1,536 targets, including shorter lists. The eligible column counts those with at least k available lines. Topics can recur between conversations. This is a warning about exposure to distractors, not an estimate of the exact error rate. No rotated answer enters the primary results.

[Scoring](../../../scripts/ledger-first/pair_alignment_score.py) regenerates each ordered prompt, checks a digest of the sequence, reconstructs the binary path from each b-prefixed bit string and checks consistent decisions on identical inputs. Paired percentile intervals resample whole conversations 10,000 times with seed 20261218. These exploratory intervals do not capture judge bias or data reuse. All drafts, calls and references containing original text remain private. Only hashes, indices, binary outcomes and aggregates are shared.

## Follow-up controls

[Capacity](diagnostic.md) counts the minimum number of forced misses under one-to-one assignment, irrespective of meaning. The [competition check](competition.md) asks which exact historical matches would be skipped because their line, reference or both had already been used. A blocked comparison can still be rejected in isolation. Its absence does not by itself indicate an erroneous choice.

[Reassigned hints](placebo.md) were frozen in [e7e52a8](hint-seal.csv) after observing the positive context result. The [assignment](../../../scripts/ledger-first/pair_alignment_placebo.py) minimizes absolute character-length difference with SciPy linear assignment. All 159 hints were swapped across conversations, 152 with exactly equal lengths. Two were outside the ordering subset. Score 157 substitutions at the original positions, keeping every other word unchanged. Requests used the same eight-slot server and trial cache while split answers were running. Neither reference events nor source IDs used for scoring determined the assignment.

## What the graph received

The [fictional case](../temporal-agreement/routes-plan.md) has 18 direct reports and two relays. The [earlier model](../temporal-action-windows/methods.md) supplies time ranges, place aliases, road bounds, anchors and a rule to mask plates affected by visibility warnings. Compare two sightings at the later receipt time and after all anchors. Each history chooses a vehicle and minute for each available report. NornicDB checks impossible hops. Hug-Mun enumerates feasible histories at minimum mismatch cost, zero here. First compare all combinations of the individual possibilities, then restrict to combinations coexisting in a history. Only a unanimous relation can be asserted. Empty histories mean conflict. This is one closed fictional world with correlated observations.

[Projection](../../../scripts/ledger-first/pair_alignment_graph.py) inserts possible trips with placement nodes for each cutoff in a fresh NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab. The [Cypher query](../../../scripts/ledger-first/pair-alignment.cypher) compares two placements belonging to one trip. The minimum and maximum identity indicators must coincide. For time order their minute differences must agree in sign. The application interprets these ranges. Only changed conclusions open a new half-open version. The version clock tracks when the evidence became available. The database recording clock supports asOf. Neither clock substitutes for the observation minute. This projection checks small-case correctness. It does not establish scalability or prove that the true trip must be represented.

[Lean](../../../evidence/identity/PairAlignment.lean) proves reference availability and no repeated nonzero reference for a validated assignment, two scan steps, abstention on empty or conflicting alternatives, uniqueness, preservation under nonempty restriction and agreement of the executable consensus check with unanimity. The [replay](../../../evidence/identity/PairAlignmentMain.lean) separately checks all 1,200 greedy paths and 1,224 synthetic relation decisions. This does not prove the parser, model judgments, enumeration completeness or database implementation.

## Reproduce

Use the private setup in [the preceding methods](../temporal-line-evidence/methods.md) with Python 3.12.16, Lean 4.23.0 on macOS arm64. LINES is the completed line evidence replay. Use new absolute output paths. [Offline script](../../../scripts/ledger-first/replay-pair-alignment.sh) compares all result tables byte for byte.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-pair-alignment.sh "$BASE" "$WINDOWS" "$LINES" "$NEW"
```

For optional fresh local grading start the verified file named gemma-ledger.gguf on loopback. In a second terminal run the Python command. Use a fresh private directory for LIVE. The ordinary replay needs no server. For fresh follow-up calls, build the control first and confirm the two sealed files against the prior hashes.

```sh
llama-server --model "$MODEL" --host 127.0.0.1 --port 19236 --parallel 8 --ctx-size 16384 --cache-ram 0 --no-cache-idle-slots --jinja --no-webui
python3 scripts/ledger-first/pair_alignment.py "$SCRATCH_ROOT" "$PWD/notes/ai-generated" "$LINES" "$LIVE"
python3 scripts/ledger-first/pair_alignment_placebo.py build "$PWD/notes/ai-generated" "$LINES" "$LIVE"
python3 scripts/ledger-first/pair_alignment_placebo.py live "$SCRATCH_ROOT" "$PWD/notes/ai-generated" "$LIVE"
```

## Verification notes

There were 30,992 distinct local requests and no truncated decisions. A preliminary interval check requested unfinished arms and failed on empty input. It was rerun on completed comparisons. The first Lean trace export used flat triples, and changing their in-memory representation also broke the indexing used by the audit. Keeping the triples internally and nesting the pair only at JSON export fixed both. The final offline replay passed 31 tests and reproduced all 21 CSVs, including the 672 repeat decisions and all six ordering conditions. The preceding graph and line replay passed 139 tests at its final stage. No model was rerun to change a decision.
