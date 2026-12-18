# AI-generated methods · Observation dates and effective intervals

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) a04f7a5 · [Exposure amendment](exposure.md) 02dd792 · [Baseline](../temporal-spans/methods.md) d8093fc · [BEAM authors, licenses and data](../beam-full/methods.md) · [Correction v1](../temporal-coverage/README.md)

## Ingestion and decision rules

[Ingestion](../../../scripts/ledger-first/observation_ingest.py) replays the 71 same-report and 42 adjacent-report candidates plus 26 older controls. The original excerpt hashes must match. The [24 new controls](../../../scripts/ledger-first/observation_controls.py) and [expected dates](expected.csv) were recorded before classification. All examples are development data. No questions, expected results or rubric IDs enter the classifier. The first full date and the first English day or week expression are marked. Deterministic sentence selection supplies candidate evidence. Single sequential local calls use Qwen4 35B A3B GSQ RCO Q2_K_XL via llama.cpp b13145-efa8709c5, temperature zero, seed 20261217, thinking disabled, four tokens maximum. Filename and build checked, weights on the reader host not rehashed. Caches may be warm.

The [roles](decisions-ingest.csv) are E for end, O for observation, M for milestone, S for start, P for plan or deadline and U for unclear or other. The model proposes one role. The [source rule](../../../scripts/ledger-first/observation_trial.py) checks the entire report separately. It requires a subject, past-tense activity, exact day or week duration and either an explicitly exclusive day boundary or an inclusive last day. A bare end date leaves the counting convention unresolved. Paired turns cannot satisfy the same-report rule.

The [four control comparisons](controls.csv) give the naive arm the date as exclusive stop and subtract the duration. The unguarded model arm uses that calculation only for E. The source-only arm ignores the model and uses the explicit counting rule. The combined arm also requires E. All new controls have separate scopes. Inferred intervals use civil day ordinals with the first day included and the stop excluded. Adding one to an inclusive last day converts it to that stop. This trial does not infer time zones, elapsed hours, partial days or business calendars.

## Graph execution and proof

[Embedded NornicDB Cypher](../../../evidence/epoch/observation_test.go) runs on fresh in-memory Badger using [orneryd/NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a), Go 1.27.4 darwin/arm64. Activity and DateMention are distinct nodes. CANDIDATE_DATE records the proposed role and the source checks. O and M create a tentative observation via HAS_OBSERVATION. Only supported E records can create an INFERRED_RANGE to an epoch-constrained State. The Go harness supplies the two convention offsets. Cypher selects the applicable mode, computes dates, checks history and reads back the persisted state. This is a multi-statement research harness. No causal edge follows from these dates.

[Lean 4.23.0](../ledger-identity/methods.md) checks [nine theorems](observation-axioms.txt) in [Observation.lean](../../../evidence/identity/Observation.lean) on typed inputs. They characterize admission, exclude non-end roles, missing support and unknown conventions, prove positive in-range arithmetic, establish last-day inclusion or exclusion and prohibit scoped conflicts and overlap. Earlier facts refer to the same occurrence on one exclusive axis. Repeated activities need distinct occurrence identifiers. The 19 extra probes isolate history and boundary errors. The natural candidates did not supply verified intervals. The history test therefore relies on constructed data. The proof assumes correct entity keys, evidence flags and complete histories. It does not certify English interpretation, execution by the database or answer quality.

## Reader comparison

Use the same epoch packets and frozen graph retrieval as the [prior study](../temporal-spans/methods.md). Both new arms show the marked literals and source turn numbers only if the two selected sentences are visible. One adds the proposed role, the other an unspecified role. Both withhold unsupported bounds. Pad the shorter hint with spaces and assert equal character counts and identical evidence after the hint block. Protect supporting turns and previously selected endpoints. Cap evidence at 16,000 characters per question. Equal character counts need not imply equal token counts. The prior copied-quote arm differs in selection and wording. The neutral arm is the closer comparison.

[Evaluation](../../../scripts/ledger-first/temporal_evaluate.py) checks all 200 temporal packets. Group coverage excludes three ambiguous and two missing source mappings. IDs count even with partial excerpts. Date visibility uses the 59 questions with at least two parsed reference dates. The fixed answer panel covers 22 questions across 11 conversations. Resample whole conversations 10,000 times with seed 20261217 for paired descriptive intervals. [Exploratory grading](../../../scripts/ledger-first/observation_exposure.py) separately selects the seven disjoint questions exposing E, O or M. No labels or answers enter that selection.

The [local reader and judge](../../../scripts/ledger-first/reader.py) use the prior [model settings and judge checksum](../temporal-ingest/methods.md). Qwen also reads, with up to 1,100 output tokens. Gemma 4 26B A4B IT UD-Q4_K_M grades blinded to arm names, up to 12 tokens. Reuse only matching request hashes. Each answer receives original and corrected v1 evaluation. Three rubric records differ on the fixed panel. Neither score is an official evaluation. [Audits](../../../scripts/ledger-first/observation_audit.py) validate the baseline, answer and judge caches, typed outputs and comparison totals.

## Additional diagnostics

The [coverage scan](../../../scripts/ledger-first/observation_support.py) inspects every frozen user turn for full dates, day/week phrases, end words and counting cues. It records [per-conversation input hashes](support.csv). Counting cues include inclusive or exclusive wording, midnight and day boundaries. These patterns do not cover all natural expressions. The [relevance audit](../../../scripts/ledger-first/observation_relevance.py) runs after packet creation using the original reference groups only. Any cited alternative counts for overlap. Both source turns must be cited for full overlap. Neither test establishes that an answer follows from the matching words.

## Reproduction

Use the [database and private environment setup](../temporal-endpoints/methods.md) and [previous run](../temporal-spans/methods.md) as prior. Set lab to a new private directory and n to this note directory. Preserve loopback aliases for request hashes. Use the same local services with no hosted fallback. From Hug-Mun run

```sh
set -eu
sh evidence/identity/check-observation.sh
"$p" -m unittest test_observation test_span test_axes test_epoch test_temporal_trial
cp -R "$prior/answers" "$prior/grades" "$prior/epoch" "$prior/spans" "$lab/"
"$p" "$d/observation_ingest.py" "$f" "$lab"
"$p" "$d/observation_trial.py" prepare "$f" "$prior" "$lab"
(cd evidence && HUG_OBSERVATION="$lab" go test -count=1 -run '^TestObservationReplay$' ./epoch)
"$p" "$d/observation_trial.py" render "$prior" "$lab"
phase() {
  "$p" "$d/temporal_evaluate.py" "$1" "$lab" "$b" "$h" "$o" spans neutral observed
}
phase coverage
phase read
"$p" "$d/observation_exposure.py" read "$lab" "$b" "$o"
phase grade
"$p" "$d/observation_exposure.py" grade "$lab" "$b" "$o"
phase compare
"$p" "$d/observation_support.py" "$f" "$lab"
"$p" "$d/observation_relevance.py" "$b" "$lab"
"$p" "$d/observation_audit.py" scored "$lab" "$prior" "$b" "$o" "$n"
```

Only non-text results and [artifact hashes](hashes.csv) accompany the code. Raw statements, model responses and local service details stay private.

## Verification

The fixed panel required 14 new answers and 11 new grades. The additional seven pairs required 14 answers and 12 grades. All finished normally. Unchanged requests were reused by hash. The input preparation, Lean results, two packet variants, source scan and relevance audit reproduced byte for byte with cached classification. The private Cypher replay passed under race. All 13 Hug-Mun evidence packages passed tests, race and vet. The linker warned about duplicate -lobjc. All 22 focused Python tests and Ruff passed. The first document check ran before the hashes were available. The final check uses the completed audit. No product change or NornicDB release qualification.
