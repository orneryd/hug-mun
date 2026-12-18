# AI-generated methods · Endpoint selection

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 4c7484c · [Previous quantity study](../temporal-quantities/methods.md) 2b727ad · [BEAM provenance and split hashes](../beam-full/methods.md) · [Report hashes](../temporal-observations/support.csv) · [Correction v1](../temporal-coverage/README.md)

## Scope

Freeze the earlier hybrid retrieval and temporal packets. The experiment changes the reference step inside this evidence pool. Retrieval and reader evidence can already contain numbers and earlier model annotations. This is neither a rebuild of ingestion nor an end-to-end value-blind test. The primary comparison adds only a tentative pair pointer when both ends resolve. It preserves the selected and previously protected turns, trimming another passage when necessary under 16,000 evidence characters. A pointer can change the remaining text. No neutral shortening control was run. Turn coverage remained 169/195 and parsed date coverage 36/59 across all arms.

[Selection](../../../scripts/ledger-first/endpoint_refs.py) takes complete visible sentences or lines up to 500 characters from raw user reports. Only this source text can enter the shortlist. It masks full dates, digits, month names and common number words. The mask can erase event identifiers and names like April, and some quantities remain expressible in words. Each side ranks by distinct shared stems, with two points for stems of six or more characters, one otherwise. Ties prefer more shared words, fewer candidate terms, then earlier turn and sentence. Keep one candidate per turn and three turns at most. Lock first place with at least two matches, half of the reference terms and a lead of at least two. The question parser uses lexical patterns and can split the wrong conjunction.

Across 200 questions, 34 did not parse. For 332 parsed ends, 85 locked, ten had no candidate and 237 went to Qwen individually. There were 191 selections and 46 abstentions. No model chose a quantity. The direct local Qwen4 35B A3B GSQ RCO Q2_K_XL server used llama.cpp b13145-efa8709c5, seed 20261217, temperature zero, no thinking and a four-token maximum with constrained letters. Filename and build checked, weights not independently rehashed. [Panel](../../../scripts/ledger-first/resolve_panel.py) retained the prior Qwen reader and local Gemma 4 26B A4B IT UD-Q4_K_M judge on b11669-620d2225c with [pinned checksum](../temporal-ingest/methods.md) and [decoding settings](../../../scripts/ledger-first/reader.py). Reuse by request hash. Thirteen fresh answers and fifteen fresh judgments, all normal stops. All other calls for grades and answers were cached. Only three of 22 rubric records changed. No hosted calls or official scoring.

## Verification boundary

[Ten Lean 4.23.0 theorems](../../../evidence/identity/PairGate.lean) cover routing, immutable locks, bounds, abstention, independence of the typed pair gate from the two days, distinct turns, scope, slot agreement, missing references, chronological order and elapsed-day arithmetic. [Axiom inventory](pairgate-axioms.txt). Inputs assume faithful shortlists, slot-to-turn bindings and correct normalization. Lean cannot establish what a sentence means, prove the model chose the intended event or verify the Python implementation.

[Join](../../../scripts/ledger-first/resolve_trial.py) loads date values for selected clauses only after a complete pair. Require a single explicit full date, local event support, compatible plan or deadline role and no recognized dispute. A synthetic wrong-object test caught an overbroad single-word match before BEAM date lookup. We required at least half of the reference terms. The grammar can still confuse similar objects. [Embedded Cypher](../../../evidence/epoch/resolution_test.go) uses a fresh Badger graph with an indexed start and paired end per request in [NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a). Python, Lean and Cypher agreed on 400 panel decisions, five stories and 71 typed probes. The stories held a four-day delay constant while returning five days, one day, unknown, unknown and zero for later, nearer, missing, reversed and same-day events.

[Scoring](../../../scripts/ledger-first/resolve_audit.py) excludes three ambiguous and two missing citation maps. All 200 use first_event and second_event groups. Coverage allows either order and overlapping groups. Ordered accuracy requires the assigned first and second turn respectively. The 58 questions with multiple parsed dates among 195 exclude one of the 59 across 200. Grouped bootstrap intervals use 10,000 paired conversation resamples with seed 20261217. Fallback minus locks gained 15.38 percentage points of citation coverage (95% interval +10.82 to +20.30) and lost 53.33 points of precision (−66.96 to −38.14). Versus first choice, the ordered difference was −3.59 points (−9.23 to +2.05). Only 11 conversations contributed to the mock credit comparison. Fallback minus guarded was −4.55 points original (−11.36 to 0) and zero corrected on every pair. These intervals are descriptive.

First choice and the [request splitting test](../../../scripts/ledger-first/resolve_suffix.py) were post hoc. The latter replayed 200 more decisions with the same selections. It split a narrow set of comma-led questions after a single date and excluded recognized uncertainty. No model rescoring. Only 500K-30-1 produced a gap. Its January 1 and 6 dates and five-day answer were checked against the original record. No claim of generalization.

## Reproduction

Use [the previous environment](../temporal-quantities/methods.md) and [Go replacement](../temporal-endpoints/methods.md) on darwin/arm64 with Go 1.27.4. Set prior to the previous quantity directory, axes to the axes run, lab to a fresh private directory and n to an output directory. Use the same local service aliases, starting the judge only for grading. From Hug-Mun run

```sh
set -eu
sh evidence/identity/check-observation.sh
sh evidence/identity/check-quantity.sh
sh evidence/identity/check-pairgate.sh
"$p" -m unittest test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial
cp -R "$prior/answers" "$prior/grades" "$prior/guarded" "$prior/epoch" "$lab/"
replay_pairs() {
  (cd evidence && HUG_RESOLUTION="$1" go test -race -count=1 -run '^TestResolutionReplay$' ./epoch)
}
"$p" "$d/endpoint_refs.py" prepare "$f" "$lab"
"$p" "$d/endpoint_refs.py" choose "$lab"
"$p" "$d/resolve_trial.py" prepare "$f" "$lab"
replay_pairs "$lab"
"$p" "$d/resolve_trial.py" render "$prior" "$axes" "$lab"
for step in coverage read grade
do
  "$p" "$d/resolve_panel.py" "$step" "$lab" "$b" "$h" "$o"
done
"$p" "$d/resolve_audit.py" audit "$lab" "$b" "$axes" "$n"
"$p" "$d/resolve_audit.py" grades "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/resolve_suffix.py" prepare "$f" "$lab"
replay_pairs "$lab/suffix"
"$p" "$d/resolve_suffix.py" score "$b" "$lab" "$n"
```

Ruff and 36 Python tests passed after lint fixes. The masked index, typed records, Lean and graph results, decisions and new packets reproduced byte for byte with frozen model selections. All 13 evidence packages passed Go tests, race and vet with the release replacement. The linker warned about duplicate -lobjc. Private replays outside this study were not selected. No NornicDB product qualification.
