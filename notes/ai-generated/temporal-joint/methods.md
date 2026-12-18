# AI-generated methods · Joint assertion selection

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 13169e7 · [Previous experiment](../temporal-resolution/methods.md) 8446991 · [BEAM authors, versions, licenses and hashes](../beam-full/methods.md) · [Report hashes](../temporal-observations/support.csv) · [Correction v1](../temporal-coverage/README.md)

## Candidate generation

[Source index and pair ranking](../../../scripts/ledger-first/joint_refs.py) process 163,559 user reports across 100 previously inspected conversations. Keep source turn and half-open Unicode character offsets for every segment. Separate sentences, selected conjunctions and question suffixes. Drop sentences with uncertainty, correction or negation cues and most questions. These are heuristics. They can discard an entire factual claim because of a later phrase, separate a verb from its subject or keep a hypothetical fragment.

Use the same 200 questions and earlier guarded hybrid evidence. Require the source slice to occur verbatim in its visible turn. Repeated text can make the exact visible occurrence ambiguous. The question splitter is unchanged. Mask explicit dates, digits and common number words for matching. Preserve selected numbered identifiers such as chapters and sprints as letter codes. Dates and full source text remain available to the original search and reader. Names such as April can still be masked.

Each side retains up to four candidates by weighted word overlap. Starting, finishing and planning cues contribute to ranking but cannot alone qualify a match. Independent selection takes the best on each side and rejects invalid pairs. Joint selection maximizes the sum of both scores plus the smaller score. Disallow duplicate masked text and overlapping source spans. The apart arm requires distinct turns. The joint and assisted arms allow two separate pieces of one turn.

Keep the top three pairs. Lock the best if each side shares at least two features and the lead is at least ten score units. Qwen chooses one whole pair or abstains on unresolved cases, one request at a time. Of 200 questions, 47 lacked a pair, 43 locked and 110 went to Qwen. It chose first 85 times, second 18, third six and abstained once. Fixed order may favor the first position. The same model later reads evidence in every arm.

## Decision and proof

The [join](../../../scripts/ledger-first/joint_trial.py) restores original assertion text after selection and reuses the [stated-day rules](../../../scripts/ledger-first/resolve_trial.py). An eligible pair only permits date lookup. The [Cypher check](../../../evidence/epoch/joint_test.go) stores two assertions linked by one proposed pair per replay ID on a fresh embedded Badger graph using [NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a). Subtraction requires two accepted civil days in order. The query tests pair eligibility and arithmetic. It does not exercise a new database primitive.

[Lean 4.23.0](../ledger-identity/methods.md) checked [12 theorems](joint-axioms.txt) in [Joint.lean](../../../evidence/identity/Joint.lean), including one shared candidate slot, immutable selection, abstention, common scope, positive in-bounds spans, same-turn disjointness, date-independent eligibility and exact nonnegative elapsed days. The [full-report replay](../../../scripts/ledger-first/joint_spans.py) checked every split list using [the Lean executable](../../../evidence/identity/JointSpans.lean). All 485,456 pieces passed. This establishes structural separation. Statements may still depend on each other for meaning or repeat one source. The proof assumes truthful report IDs, offsets, slot bindings, text comparison and date inputs. It does not certify parsing or the correctness of a selected fact.

[Tests](../../../scripts/ledger-first/test_joint.py) cover a five-day rental example in either mention order, same-clause reuse, identifier masking, uncertainty, abstention and invalid boundaries. Python, Lean and Cypher agreed on 800 panel decisions and 144 typed probes. A separate rebuild with frozen choices reproduced the index, typed inputs, both decision files, exposure and new packets byte for byte.

## Evaluation

[Scoring](../../../scripts/ledger-first/joint_audit.py) uses first_event then second_event groups, excluding three ambiguous and two missing mappings. Matching both turns in order is a proxy. The 19 questions whose source groups require the same turn cannot distinguish assertions by citation alone. Equal-count checks sort by pair margin then question-name digest, truncating both selectors to their smaller attempt count where needed. Paired intervals resample conversations 10,000 times with seed 20261217. The experiments are correlated and exploratory.

[Reader and grading](../../../scripts/ledger-first/joint_panel.py) use the same Qwen4 35B A3B GSQ RCO Q2_K_XL reader on llama.cpp b13145-efa8709c5 and local Gemma 4 26B A4B IT UD-Q4_K_M mock judge on b11669-620d2225c. Reader filename and build verified, weights not rehashed. [Judge checksum](../temporal-ingest/methods.md) verified. Temperature zero and seed 20261217, thinking disabled, four-token resolver and [unchanged reader and judge settings](../../../scripts/ledger-first/reader.py). The fixed 22-question panel has 11 conversations. Score identical answers against original and corrected v1 rubrics, reusing exact request hashes. Only three rubric records change. No paid calls or official evaluation.

New hints quote up to 75 characters per selected assertion, with tentative arithmetic when available. Preserve both selected turns and earlier protected turns while trimming another passage if necessary. This can change wording, salience and unrelated context. Each packet stays within 16,000 evidence characters. Only the two joint arms get new reader packets. The earlier fallback comparison also changes masking, candidate ranking, filtering and hint format.

[Exploratory ablation](../../../scripts/ledger-first/joint_diagnostic.py) reranks the same visible reports with and without the question and uncertainty filters. Unfiltered splitting retains trailing advice as a separate searchable piece. The sentence variant also omits conjunction splitting. The fallback diagnostic uses unfiltered sentences only where the strict method returns no pair. These are retrieval leads only. No arithmetic, model selection or grading used the extra material.

## Reproduction

Use [the previous environment](../temporal-resolution/methods.md) and [Go replacement](../temporal-endpoints/methods.md) with Go 1.27.4 darwin/arm64. Set prior to the resolution directory, quant to quantities, axes to the axes run, pn to the previous study note directory, lab to a new private directory and n to a fresh output directory. Use the prior local service aliases and start the judge for grading. From Hug-Mun run

```sh
set -eu
sh evidence/identity/check-observation.sh
sh evidence/identity/check-quantity.sh
sh evidence/identity/check-pairgate.sh
sh evidence/identity/check-joint.sh
"$p" -m unittest test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial
cp -R "$prior/answers" "$prior/grades" "$prior/guarded" "$prior/fallback" "$prior/epoch" "$lab/"
"$p" "$d/joint_refs.py" prepare "$f" "$lab"
"$p" "$d/joint_refs.py" select "$lab"
"$p" "$d/joint_spans.py" "$f" "$lab"
"$p" "$d/joint_trial.py" prepare "$f" "$lab"
(cd evidence && HUG_JOINT="$lab" go test -race -count=1 -run '^TestJointReplay$' ./epoch)
"$p" "$d/joint_trial.py" render "$f" "$quant" "$axes" "$lab"
for step in coverage read grade
do
  "$p" "$d/joint_panel.py" "$step" "$lab" "$b" "$h" "$o"
done
"$p" "$d/joint_audit.py" audit "$lab" "$b" "$pn" "$n"
"$p" "$d/joint_audit.py" grades "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/joint_diagnostic.py" prepare "$lab" "$f"
"$p" "$d/joint_diagnostic.py" score "$b" "$lab" "$n"
```

Ruff and 43 Python tests passed after lint fixes. All 13 Go evidence packages passed tests, race and vet with the release replacement. The linker warned about duplicate -lobjc. Unrelated private replays and full NornicDB release qualification were outside scope.
