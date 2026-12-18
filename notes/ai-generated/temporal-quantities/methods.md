# AI-generated methods · Typed time quantities

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 2fa522b · [Contrast clarification](contrast.md) 90c33b2 · [Previous run](../temporal-observations/methods.md) bf72a64 · [BEAM authors, licenses and hashes](../beam-full/methods.md) · [Frozen report hashes](../temporal-observations/support.csv) · [Corrections v1](../temporal-coverage/README.md)

## Input and controls

[Ingestion](../../../scripts/ledger-first/quantity_ingest.py) scans English day and week expressions including hyphenated forms. The [final inventory](inventory.json) uses tighter number boundaries than the preliminary estimate. Select every local cue match and the same marked occurrence in the previous 113 reports. The union has 182 expressions, including 75 cue matches and six in both sets. This selection cannot measure recall over all expressions. User text is the only model input beyond instructions and quantity markers. No scoring metadata or questions enter classification.

[Controls](../../../scripts/ledger-first/quantity_controls.py) contain 39 marked expressions across 34 reports. [Expected values](expected.csv) predate evaluation. Each story supplies three queries, at most one expected value of each kind. The scorer withholds competing distinct values. Sources, controls, prompts and outputs are development evidence. No claim of unseen generalization.

Qwen4 35B A3B GSQ RCO Q2_K_XL on llama.cpp b13145-efa8709c5 ran one request at a time, temperature zero, seed 20261217, thinking disabled, four output tokens maximum. The reader host filename and build were checked. Weights were not rehashed. [Codes](../../../scripts/ledger-first/quantity_rules.py) represent activity D, late L, early R, after G, before B or unknown U. Before swaps the event order. Early produces a negative schedule deviation. The signed schedule measure also includes stated postponements and can describe a revised schedule without actual completion. A reported delay alone cannot establish when completion occurred.

The main source grammar looks for local syntax, a positive exact value and no recognized uncertainty. Stricter patterns supply ordered endpoint names. They are local lexical keys and can fail for aliases, repeated events, questions, negation outside the window or ambiguous speakers. The model-only diagnostic supplies the model's role to both inputs, bypassing source-role agreement. The deterministic arm does the same with the parser's role. The guarded arm requires equality. In [control results](controls.csv), value columns score role and signed number alone. Bound columns additionally require the supplied local endpoint pair. The controls supply the extracted pair to the query, so this stage cannot independently validate its interpretation. The first-number baseline uses the first magnitude for every query, getting 20/26 values by coincidence and answering all 76 unsupported queries. The [sentence-only diagnostic](../../../scripts/ledger-first/quantity_sentence.py) leaves source checks intact and changes only the model excerpt. It uses Python replay after initial results and does not enter BEAM grades.

## Proof and graph

[Lean 4.23.0](../ledger-identity/methods.md) verifies [ten theorems](quantity-axioms.txt) in [Quantity.lean](../../../evidence/identity/Quantity.lean). They cover the gate, measure agreement, non-substitution, missing and reversed endpoints, scope, report cutoff, sign and arithmetic. In particular, a late or early claim cannot answer a gap query. Proof assumptions include correct normalized days, roles, distinct event identifiers and question bindings. The model does not formalize English interpretation or aggregation across conflicting claims.

[Embedded Cypher](../../../evidence/epoch/quantity_test.go) on [orneryd/NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a) stores a distinct quantity between two boundary nodes. The proposal query checks source agreement and computes signed days. The answer query additionally requires the right measure, ordered keys, conversation and report cutoff. Each test request is isolated by ID in a fresh in-memory Badger graph per replay. This checks individual decisions, without rebuilding global identities. Python, Lean and Cypher agreed on 1,159 primary requests, comprising 351 control checks, 728 real candidate checks and 80 typed probes. They are repeated decisions, not independent data points.

[Follow-up queries](../../../scripts/ledger-first/quantity_demo.py) independently parse four questions for each of four control stories. The two arms execute 64 candidate checks and return [32 query outcomes](demo.csv). A separate [delay scan](../../../scripts/ledger-first/quantity_delays.py) tests explicit object and noun constructions against all frozen reports. It generates a lateness question and a deliberately mismatched gap request for each of four reports. The [eight extra decisions](delay-check.csv) test bindings, not BEAM answer quality. The grammar was motivated by a known miss and needs independent evaluation.

## Evaluation

[Packet assembly](../../../scripts/ledger-first/quantity_trial.py) starts from epoch evidence with the existing hybrid and temporal retrieval frozen. For visible source-supported snippets it protects the turns and previously selected endpoints. Neutral, agreement and source-only text occupy equal character counts with identical remaining excerpts. Unknown quantity roles stay neutral. Unmatched endpoints receive tentative hints only. No primary BEAM question received a direct numeric answer from this path. The context cap is 16,000 evidence characters, not tokens.

[Local evaluation](../../../scripts/ledger-first/quantity_panel.py) checks 200 temporal packets, 195 usable citation mappings and 59 questions with multiple parsed dates. Three ambiguous and two missing mappings stay excluded. Turn coverage can count partial excerpts. The same Qwen reader and Gemma 4 26B A4B IT UD-Q4_K_M judge use the [prior settings](../temporal-observations/methods.md) and [judge checksum](../temporal-ingest/methods.md). Exact request hashes allow reuse. The main comparison required four new answers and four fresh judgments. The exploratory four questions required eight answers and six judgments. All finished normally. Identical answers receive original and corrected v1 scoring. Only three main-panel rubric records differ. No paid calls or official evaluation.

[Paired comparisons](comparisons.csv) resample the 11 conversations behind 22 questions 10,000 times with seed 20261217. The guarded difference versus the previous run is zero for every pair. The earlier epoch difference is −4.55 percentage points with a descriptive interval of −13.64 to 0. Only two panel questions saw new hints. A zero observed difference cannot establish equivalence. [Cache and result audit](../../../scripts/ledger-first/quantity_audit.py) · [Run hashes](hashes.csv).

## Reproduction

Use the [same Go module replacement](../temporal-endpoints/methods.md), Go 1.27.4 darwin/arm64 and [private workspace](../temporal-observations/methods.md). Set prior to the observation run, lab to a fresh directory and n to the current study. Preserve local service aliases. From Hug-Mun run

```sh
set -eu
sh evidence/identity/check-observation.sh
sh evidence/identity/check-quantity.sh
"$p" -m unittest test_quantity test_observation test_span test_axes test_epoch test_temporal_trial
cp -R "$prior/answers" "$prior/grades" "$prior/epoch" "$prior/observed" "$lab/"
replay() {
  (cd evidence && HUG_QUANTITY="$1" go test -count=1 -run '^TestQuantityReplay$' ./epoch)
}
"$p" "$d/quantity_ingest.py" "$f" "$prior" "$lab"
"$p" "$d/quantity_trial.py" ingest "$f" "$lab"
"$p" "$d/quantity_trial.py" prepare "$prior" "$lab"
replay "$lab"
"$p" "$d/quantity_trial.py" render "$prior" "$lab"
for step in coverage read grade
do
  "$p" "$d/quantity_panel.py" "$step" "$lab" "$b" "$h" "$o"
done
"$p" "$d/quantity_sentence.py" "$lab"
"$p" "$d/quantity_audit.py" "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/quantity_demo.py" prepare "$lab" "$n"
replay "$lab/demo"
"$p" "$d/quantity_demo.py" check "$lab" "$n"
"$p" "$d/quantity_delays.py" prepare "$f" "$lab" "$n"
replay "$lab/delays"
"$p" "$d/quantity_delays.py" check "$f" "$lab" "$n"
```

The initial Lean build flagged an unused premise and coercions in arithmetic proofs. The initial Python regression suite lacked the earlier Axes module. Corrected proof scripts and prerequisite builds passed. After formatting, Ruff and 27 Python tests passed. All 13 evidence packages passed Go tests, race and vet. The private primary replay also passed under race. The linker warned about duplicate -lobjc. Frozen records, typed input, indices, Lean decisions, exposure and all three new packets reproduced byte for byte from cached model responses. The earlier observation audit reproduced its CSVs after extracting shared verification. No full NornicDB product qualification was attempted.
