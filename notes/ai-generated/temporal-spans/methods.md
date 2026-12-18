# AI-generated methods · Source spans and entity timelines

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 1a1dcd1 · [Baseline](../temporal-axes/methods.md) 868f72c · [BEAM authors, licenses and data fingerprints](../beam-full/methods.md) · [Correction v1](../temporal-coverage/README.md) · [Run hashes](hashes.csv)

## Admission

The [candidate generator](../../../scripts/ledger-first/axes_ingest.py) supplies 71 single and 42 adjacent user reports across the same 100 conversations plus 26 [previously labelled controls](../temporal-axes/expected.csv). Only the first supported date and first day/week duration are marked. Inputs match the previous hashes. No questions, rubrics or scoring IDs enter ingestion.

[Qwen extraction](../../../scripts/ledger-first/span_ingest.py) uses one request at a time via local llama.cpp. Qwen4 35B A3B GSQ RCO Q2_K_XL, build b13145-efa8709c5, filename and build checked, remote weights not rehashed. Temperature zero, seed 20261217, thinking disabled. Array grammar, 220 tokens, up to 180 characters per field with some punctuation excluded. All 139 returned stop. Empty, malformed in meaning or punctuation-only fields remain failures when they lack the marker. A constrained array can still have the wrong content.

The [validator](../../../scripts/ledger-first/span_trial.py) requires exact reconstruction of the full report from prefix, quote and suffix with the designated literal in the quote. This tests occurrence, without establishing semantic support or distinguishing repeated occurrences. A separate parser checks the subject before an explicit start or end verb, phase, and date. The subject must match the proposed name. The [direct](../../../scripts/ledger-first/epoch_ingest.py) and [paired](../../../scripts/ledger-first/epoch_bridge.py) syntax checks still apply. The paired rule requires matching project names. Only observed starts or immediate handoffs can yield an exclusive stop. No schedule becomes an observation.

Scan earlier accepted [milestone](../temporal-milestones/methods.md) dates marked on in the same conversation, verify report hashes, and retain only standalone named phase statements. Also track accepted exclusive intervals in report order. Earlier observations of a different day for the same phase boundary block admission. So do overlapping intervals on the same exclusive phase axis. This assumes one occurrence per named phase and no unmodelled corrections. Repeated phases, concurrent tracks and aliases need richer keys. No natural candidate had qualifying typed history. History effects here are synthetic.

A separate [post hoc join](../../../scripts/ledger-first/span_history.py) checks the [existing frozen entity histories](../entity-first/methods.md) using unique marked literals contained in source-checked occurrence offsets. It checks common topic and recorded date through the current turn, then tests strictly earlier records separately. No query vectors or scores enter that calculation. Topic identifiers came from prior offline grouping. This diagnostic cannot establish online identity accuracy and did not affect the reader.

## Verification

[Lean 4.23.0](../ledger-identity/methods.md) checks the [nine theorems](grounded-axioms.txt) in [Grounded.lean](../../../evidence/identity/Grounded.lean) over the earlier Axes decision. An admitted interval requires both literal witnesses, matching nonempty identity, a supported start and no relevant history conflict. The proof covers nonoverlap, adjacency, irrelevant history and elapsed days. It assumes correct upstream source selection, markers, identity keys, role flags and complete trusted history. It does not verify the English, parser, database or model.

[Embedded Cypher](../../../evidence/epoch/grounded_test.go) rechecks the same snapshots in isolated in-memory Badger on [orneryd/NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a), Go 1.27.4 darwin/arm64. It links candidates to history, checks conflicts, computes stops and writes admitted states under the temporal epoch constraint. Python constructs histories sequentially. Lean and Cypher independently replay those inputs. Each arm has 139 candidates and 19 additional typed checks, with the latter repeated across arms. These are finite comparisons. The alternate histories share one synthetic statement and use independent graph scopes.

## Evaluation

Start from frozen epoch packets. Add source quotes and a warning or derived stop only when both quotes are visible. Protect those turns and prior endpoints against clipping. Retain the 16,000-character cap. This changes wording, hint frequency and possibly clipping together. No retrieval rebuild. [Evaluation](../../../scripts/ledger-first/temporal_evaluate.py) checks 200 questions, excluding three ambiguous and two missing source mappings for group coverage. A turn ID counts even if its excerpt is partial. Separately check visibility of all parsed dates on 59 questions.

Use the same 22-question panel and [reader and local mock judge](../temporal-ingest/methods.md). Qwen also reads. Gemma 4 26B A4B IT UD-Q4_K_M grades without the arm name. Reuse exact request hashes only. Score each answer twice, with three changed rubrics. Bootstrap 11 conversation clusters 10,000 times, seed 20261217. No held-out or official evaluation. No paid calls.

The [post hoc selection diagnostic](../../../scripts/ledger-first/span_select.py) supplies deterministic source sentences and extracts a candidate name with the same parser. Qwen selects a relation with a four-token maximum. It changes the prompt, name extraction and output format together. It did not enter the scored comparison.

## Reproduction

Use the [prior module and private environment setup](../temporal-endpoints/methods.md) with the same server aliases and flags. Set prior to the axes trial, mile to the milestone trial, entities to the entity-first inputs, lab to a new private directory and n to this note directory. Keep the [private caches](../temporal-axes/methods.md) outside Git. From Hug-Mun run

```sh
set -eu
sh evidence/identity/check-grounded.sh
"$p" -m unittest test_span test_axes test_epoch test_temporal_trial
cp -R "$prior/answers" "$prior/grades" "$prior/epoch" "$prior/axes" "$lab/"
replay() {
  "$p" "$d/span_trial.py" prepare "$f" "$mile" "$1"
  (cd evidence && HUG_GROUNDED="$1" go test -count=1 -run '^TestGroundedReplay$' ./epoch)
}
"$p" "$d/span_ingest.py" "$f" "$lab"
replay "$lab"
"$p" "$d/span_trial.py" render "$prior" "$lab"
for step in coverage read grade compare
do
  "$p" "$d/temporal_evaluate.py" "$step" "$lab" "$b" "$h" "$o" epoch axes spans
done
"$p" "$d/span_history.py" "$entities" "$lab"
"$p" "$d/span_select.py" "$f" "$lab/select"
replay "$lab/select"
"$p" "$d/span_audit.py" "$lab" "$prior" "$b" "$o" "$n"
```

The first Lean build rejected a string operation and tactic. The theorem counter initially expected eight instead of nine. Both checks passed after correction. One Go setup attempt could not resolve runtime. The same installed toolchain succeeded on retry. Go tests, race and vet passed across 13 Hug-Mun packages, including an additional private primary replay under race. The linker warned about duplicate -lobjc. Eighteen focused Python tests passed. Primary typed inputs, Lean output, extraction log, decision log and packets reproduced byte for byte from cached model output. No NornicDB product changes or full product qualification.

A raw byte comparison of the exploratory Cypher and Lean outputs reported EOF. Both arms differed only by the single trailing newline from Lean. The parsed JSON arrays matched exactly in the [audit](../../../scripts/ledger-first/span_audit.py).
