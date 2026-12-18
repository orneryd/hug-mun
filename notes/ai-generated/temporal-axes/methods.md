# AI-generated methods · Three independent ingestion prompts

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol and control labels](protocol.md) 73371f0 · [Previous study](../temporal-endpoints/methods.md) 5954468 · [Data versions, authors, licenses and hashes](../beam-full/methods.md) · [Local corrections v1](../temporal-coverage/README.md)

## Ingestion

The [same filters](../../../scripts/ledger-first/epoch_ingest.py) identify 71 reports with an explicit day and duration. [Adjacent reports](../../../scripts/ledger-first/epoch_bridge.py) contribute another 42 with the date in the preceding user turn. The first supported day and first day/week expression are used. Some are plans, examples or rates. These 113 candidates are not an exhaustive set of events. No question, endpoint label or reference answer enters ingestion.

[Qwen 35B](../../../scripts/ledger-first/axes_ingest.py) receives the same report data in three separate local llama.cpp requests. One decision per prompt. Independence here means no previous prediction is shown. The model, excerpts and likely errors are shared. Qwen4 35B A3B GSQ RCO Q2_K_XL, b13145-efa8709c5, filename and build checked, remote weights not rehashed. Temperature zero, seed 20261217, thinking disabled, four tokens maximum, one-letter constrained output. Sequential calls with potentially warm caches. No paid calls.

| Decision | Codes |
|---|---|
| Identity of the dated and duration subjects | S same, D different, U uncertain |
| Status of the duration | A actual, P planned, R relative or rate, U uncertain |
| Meaning of the day | H immediate handoff, S explicit start, G gap or offset, E end or deadline, U uncertain |

Identity is a pairwise judgment. There is no global entity merge. Status describes the kind of assertion, not a full application state vocabulary. The reusable [source checks](../../../scripts/ledger-first/axes_trial.py) still require narrow supporting wording. Cross-report transitions require explicit matching project names, an ended phase and an immediate transition. Nonmatches are withheld. The model can propose an actual interval only with same identity, actual status and a source-supported direct start or immediate handoff. A separate explicit schedule construction with direct-start timing can only produce a projection.

## Controls and proof

The [prelabelled controls](expected.csv) include the previous eight single and six paired examples and [12 additional examples](../../../scripts/ledger-first/axes_controls.py). They were authored for these rules. Their labels specify whether the evidence licenses an exact observed interval, not what actually happened in the world. The [baseline replay](../../../scripts/ledger-first/axes_baseline.py) compares the old joint prompt, the old overlap rule, a deterministic source-only control and three independent predictions. The deterministic control relies on the same syntax guards with no model veto. No synthetic answer is included in BEAM.

[Lean 4.23.0](../ledger-identity/methods.md) checks [Axes.lean](../../../evidence/identity/Axes.lean) over the previous EpochGate definitions. The [11 theorems](axes-axioms.txt) characterize the typed gate, exclude foreign scope and future evidence, require support for handoffs, separate schedules and check interval bounds and duration. The [executable](../../../evidence/identity/AxesMain.lean) and [Cypher](../../../evidence/epoch/axes_test.go) process the same records. All 60 possible triples are also crossed with direct, immediate, gap and schedule controls. This is finite implementation evidence. The proof does not establish that free text was interpreted correctly or that scores generalize.

Use the same [NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a) as before, darwin/arm64, Go 1.27.4. Each replay opens an isolated in-memory Badger store. Cypher applies the typed checks and computes exclusive stops. Accepted candidates are linked to evidence and written with a temporal.epoch constraint. Candidate streams are isolated by identifier. This does not test a multi-report shared entity history. Projections are stored separately.

## Evidence and grading

Freeze the prior 200 epoch packets, hybrid ranks, promotion, temporal traversal, endpoint matches and day calculations. Add tentative classifications only when the date and duration strings occur in the corresponding visible turns. Protect those turns and the previous selected endpoints from shortening. Accommodate hints within 16,000 characters using the [previous packer](../../../scripts/ledger-first/epoch_trial.py). Unverified proposed starts are marked unverified. The reader does not see an exact interval for a failed gate. The evidence comparison tests the hints and any clipping together. Source coverage counts entire turn IDs even when excerpts are partial.

Use the same [22-question selection and local evaluation](../../../scripts/ledger-first/temporal_evaluate.py) in 11 conversations. Identical saved answers are graded on both label versions. Only three rubric records differ. Prior requests can be reused only by hash. Gemma 4 26B A4B IT UD-Q4_K_M uses the [prior hash and settings](../temporal-ingest/methods.md). Local grades are 0, 0.5 or 1. Report descriptive 95% paired intervals for differences from the epoch control resampling conversations 10,000 times, seed 20261217. This previously examined sample has no official or held-out status. Qwen both classifies and reads. Gemma sees the rubric and answer without an arm name.

## Sensitivity

The [post hoc diagnostic](sensitivity.md) holds the text, model, decoding, identity and status fixed. [Definition order and letter reassignment](../../../scripts/ledger-first/axes_sensitivity.py) and [priority wording](../../../scripts/ledger-first/axes_priority.py) are separate perturbations. The 20 BEAM examples are selected by hashes without scoring annotations. [Audits](../../../scripts/ledger-first/axes_audit.py) compare decisions and control outcomes. No alternate prompt entered the graded run.

## Reproduction

Use the [previous module setup and workspace layout](../temporal-endpoints/methods.md) with prior set to the completed endpoint trial, lab to a new private workspace and n to this study directory. Use the same model aliases and loopback reader and judge settings. Retain the private original classifier, reader and grading caches with their hashes. Run from Hug-Mun with the pinned database replacement, GOFLAGS and LEAN_PATH as before.

```sh
set -eu
sh evidence/identity/check-axes.sh
"$p" -m unittest test_axes test_epoch test_temporal_trial
cp -R "$prior/duration-cache" "$lab/joint-cache"
cp -R "$prior/answers" "$prior/grades" "$lab/"
replay_axes() {
  (cd evidence && HUG_AXES="$1" go test -count=1 -run '^TestAxesReplay$' ./epoch)
}
"$p" "$d/axes_ingest.py" "$f" "$lab"
"$p" "$d/axes_trial.py" prepare "$f" "$lab"
replay_axes "$lab"
"$p" "$d/axes_trial.py" render "$prior" "$lab"
"$p" "$d/axes_sensitivity.py" "$f" "$lab"
"$p" "$d/axes_trial.py" perturb "$lab"
replay_axes "$lab/sensitivity"
for step in coverage read grade compare
do
  "$p" "$d/temporal_evaluate.py" "$step" "$lab" "$b" "$h" "$o" epoch axes
done
"$p" "$d/axes_audit.py" paired "$lab" "$prior" "$b" "$o"
"$p" "$d/axes_baseline.py" "$f" "$prior" "$lab"
replay_axes "$lab/baseline"
"$p" "$d/axes_priority.py" "$f" "$lab"
replay_axes "$lab/priority"
"$p" "$d/axes_audit.py" checks "$lab" "$prior" "$n"
```

Private transcripts, local service addresses, model weights and raw reader responses stay outside Git. The original control string literals are unchanged from 73371f0. A later automated formatting pass changed line wrapping.

## Verification record

Go tests and race tests passed in all 13 Hug-Mun evidence packages with the pinned module and build flags, as did go vet. The private replay also passed under the race detector for the primary and grid records. The macOS linker reported duplicate -lobjc flags. Thirteen focused Python tests and Ruff passed. Lean's first compile exposed an incorrect proof destructuring pattern. Correcting the proof left the gate unchanged and the theorem inventory passed. The saved primary packets, typed inputs, Lean output and decision CSV reproduced byte for byte. All 127 historical joint and normalized observed decisions matched the earlier run. This work did not change NornicDB or run its full product test suite.
