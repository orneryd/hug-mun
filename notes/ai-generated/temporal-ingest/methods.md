# AI-generated methods · Temporal ingestion

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) at 6afc042. Reused the [BEAM corpus and split checksums](../beam-full/methods.md), [v1 local corrections](../temporal-coverage/README.md), [private user-turn hashes](../ledger-query/datasets.csv) and [cached BGE-M3, keyword and hybrid rankings](../beam-m3/methods.md). The ranking cache came from the previous build. The live [NornicDB](https://github.com/orneryd/NornicDB/tree/d2c1d0fabacc225e675ef08205d50e20d62b0e0a) graph used release/v1.5.6 at d2c1d0f, verified 17 December. Local-only reads went through direct llama.cpp endpoints. No Heimdall or Bifrost.

## Ingestion

[Measurement parser](../../../scripts/ledger-first/binding_ingest.py) and [Lean gate](../../../evidence/identity/Binding.lean). The parser retains supported rate denominators, declines unsupported compound rates, blocks dotted version fragments and context-marked HTTP codes, excludes plural calendar periods as object counts and expands intent cues. This is conservative. Genuine counts, calendar durations and unrelated observations near a target can be lost. The [regressions](regressions.csv) revisit six known errors. The [old and new inputs](../measure-bindings/methods.md) use the same 562,458 spans. Ten Lean theorems constrain admission, visibility, conflicts and replacements given field values. The parser, model, inferred event role and database semantics remain outside those proofs.

[Date classification](../../../scripts/ledger-first/temporal_classify.py) runs without questions or labels. Use the first full supported date in a report, skipping invalid first dates. Review at most eight turns per conversation by SHA-256 of the key and turn for a bounded model comparison. Process in report order. Give the model the same excerpt and one earlier excerpt with at least two common filtered words when available, maximizing overlap and preferring the latest tie. No generated role feeds the next prompt. The four roles are occurred (A), planned (B), reference (C), unclear (D). They are tentative hints. Measurements and the other date roles are held fixed. The comparison concerns this bounded decision only. It cannot establish an advantage for end-to-end LLM ingestion.

## Live retrieval

[Graph builder and packet selection](../../../scripts/ledger-first/temporal_packets.py), [Go traversal](../../../evidence/accessprobe/retrieval_test.go) and [policy](../../../evidence/accessprobe/main.go). Each arm starts with an empty in-memory Badger database per conversation. Index sources and constrain half-open single-turn report slots by scope, property and unit with temporal.epoch. A role is a search property. For each property and unit, link consecutive reports across gaps via NEXT_REPORT on ordinary nodes. A link can cross subjects. It cannot prove identity, causality or supersession. No native edge-to-edge links.

Run db.temporal.asOf at the completed import snapshot, once per channel per prompt. This is a database snapshot, not an assertion that a value was valid on the day of the event. The [separate database controls](../../../evidence/accessprobe/binding_test.go) test earlier snapshots, overlaps, gaps, unchanged evidence and promotion. The panel takes dates as hints and does not filter endpoint questions to one effective day. A materialized target registers one ON ACCESS read per channel. The third access triggers review_tier. Access counts persist into the second question in the same conversation. Agreement across channels can trigger promotion within a single question. Repeated reads cannot make a claim true.

The hybrid top 24 and the union of linked targets are candidates. Score hybrid ranks 24 through 1, plus three per distinct shared term, three for an occurrence or plan, three for a linked target and four for a promoted target. Earlier turns win ties. Pack in that order and show in report order. At most 1,000 characters per report, including up to three separate tentative hints only for untruncated reports. The full evidence limit is 16,000 characters including headers and hints. The hybrid baseline also includes assistant excerpts and different clipping. Compare direct, traversal and promotion within this study to isolate ranking effects. The [channel union follow-up](union-plan.md) at fcbb9db additionally allows single-channel candidates without hybrid rank points. It leaves all original packet hashes unchanged.

## Evaluation

[Coverage, reader and mock grades](../../../scripts/ledger-first/temporal_evaluate.py). After retrieval, identify each cited group using original user IDs. A packet needs a turn from each group. Exclude empty groups and duplicate mappings from this measure. Turn presence can overstate support when clipped. Count every distinct day parsed from time points appearing in the evidence for the 59 questions with at least two such days, even if linked to another event. The [miss audit](../../../scripts/ledger-first/temporal_misses.py) tests successively larger source sets after a miss. It does not assign a unique cause. Percentile intervals use paired resampling of whole conversations with replacement 10,000 times, NumPy seed 20261217. They exclude model variability and the effect of selecting known questions.

[Local models and provenance](../ledger-first/methods.md), [decoding and grading](../../../scripts/ledger-first/reader.py). Qwen4 35B A3B GSQ RCO Q2_K_XL, llama.cpp b13145-efa8709c5. Loaded filename and build checked, remote weights not rehashed. The [Gemma 4 26B A4B IT UD-Q4_K_M](../model-matrix/methods.md) file matched SHA-256 f2c28b3dc4776931ac6f879e11f203dec637ea0f14267a86ec8f6165f63f293f. Temperature zero, thinking disabled, seed 20261217. One request at a time. Prefix caches may be warm. Reuse identical classifier inputs, question packets and grading prompts by hash. The reader never sees annotations. Only the judge sees a reference, rubric, question and saved answer, with no arm name. Original and corrected grade inputs differ on exactly three items. The judge is a local whole-answer approximation. Neither grader nor reader is independently validated. Qwen also reads the records it helped classify. The [masked inspection](role-plan.md) uses a separate Codex judgment.

## Reproduction

Use the [previous workspace layout and version pins](../measure-bindings/methods.md) for P, D, N, PREV, PR, F and B, plus H for the original BGE-M3 hybrid workspace, OLD for the original measurement workspace, O for local [corrected labels](../temporal-coverage/README.md), Y for this note directory and L for a new private directory. Set the two LEDGER ports and reader key file locally as in [reader.py](../../../scripts/ledger-first/reader.py). Keep credentials outside the tree. Use absolute paths and the documented Lean toolchain on PATH. Run the following from Hug-Mun. Preserve scores only after every stage succeeds.

```sh
set -eu
umask 077
mkdir -p "$L/build" "$L/release" "$L/stores"
export LEAN_PATH="$L/build" PYTHONPATH="$D" GOMAXPROCS=2 GOWORK=off
sh evidence/identity/check-binding.sh
"$P" -m unittest test_binding test_temporal_trial test_semantic_time
"$P" "$D/binding_ingest.py" "$PREV" "$PR" "$F" "$L" "$L" > "$L/ingest.log"
"$P" "$D/binding_live.py" select "$L" "$L"
git -C "$N" archive d2c1d0fabacc225e675ef08205d50e20d62b0e0a | tar -x -C "$L/release"
cp evidence/go.mod "$L/check.mod"
cp evidence/go.sum "$L/check.sum"
(cd evidence && go mod edit -modfile="$L/check.mod" -replace=github.com/orneryd/nornicdb="$L/release")
export GOFLAGS="-mod=readonly -modfile=$L/check.mod -tags=noui,nolocalllm -p=2"
(cd evidence && HUG_MUN_MEASURES="$L/cases.json" go test -count=1 -v -run '^TestBindingTimeline$' ./accessprobe) > "$L/integrated.log"
echo 0 > "$L/integrated.status"
"$P" "$D/binding_live.py" audit "$L" "$L"
for arm in rules qwen
do
  "$P" "$D/temporal_classify.py" "$F" "$L" "$arm"
  "$P" "$D/temporal_packets.py" prepare "$L" "$H" "$F" "$arm"
  (cd evidence && HUG_MUN_PANEL="$L/$arm" go test -timeout 15m -count=1 -v -run '^TestMeasuredRecall$' ./accessprobe)
  "$P" "$D/temporal_packets.py" render "$L" "$H" "$F" "$arm"
done
for step in coverage read grade compare
do
  "$P" "$D/temporal_evaluate.py" "$step" "$L" "$B" "$H" "$O" rules qwen
done
"$P" "$D/temporal_misses.py" "$L" "$B" "$H" rules qwen
"$P" "$D/temporal_audit.py" "$L" "$OLD" rules qwen
"$P" "$D/temporal_sample.py" "$L" "$Y" rules qwen
```

The local reader ran the rules packets first and reused identical cached inputs when processing both arms. To reproduce the original warm-cache order, run read and grade for rules alone before each respective joint pass. Exact generations may vary. The local judge does not measure official scores.

[Independent audit](../../../scripts/ledger-first/temporal_audit.py) rechecks fact hashes, the six reviewed errors, non-reviewed roles, channel touches, packet hashes and budgets. See the [proof inventory](axioms.txt), [machine inspection](../../../scripts/ledger-first/temporal_sample.py) and [offline tests](../../../scripts/ledger-first/test_temporal_trial.py). The [exposure table](exposure.csv) counts whether a cited turn belonged to the date pool or had a changed role. Such a turn may contain several events. Exposure and channel union results are exploratory. The Go race check covered the access probe with 64 real pairs and its constructed panel. The full retrieval panels ran without race instrumentation. No product or manuscript changes.
