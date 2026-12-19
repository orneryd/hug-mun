# AI-generated methods · Year evidence and conditional schedules

Codex · 19 December 2026 · Fixed-context development comparison · Independent review pending

[Results](README.md) · [Plan](protocol.md) 29689a1 · [Prediction freeze](results/frozen.csv) e72ee56 · [Follow-up](follow-up.md) 14f81db · Final code references identify orneryd/hug-mun dabaee9. Sources checked locally on 19 December 2026.

## Inputs and controls

Rebuilt [the amended versioned verifier](../temporal-fact-times/methods.md) from 7b13312, including the earlier 16 constructed contrasts. Reuse the [BEAM and BEAM-10M versions, licenses and checksums](../beam-full/methods.md), [corrected-v1 sensitivity overlay](../temporal-coverage/README.md), [fixed parallel contexts](../temporal-parallel/methods.md), [distinct slots](../temporal-stages/results/plain.csv), [Luna question spans](../temporal-actions/methods.md), [masked source windows](../temporal-reconstruction/methods.md) and [prior source and day audit](../temporal-fact-times/results/pairs.csv). Original prompts and decoding settings apply. Derived BEAM annotations retain CC BY-SA 4.0. No fresh inference, external judge, real reports or changes to the dataset.

The [trial](../../../scripts/ledger-first/qualified_trial.py) rechecks ordered passage hashes and the cap of 24 user turns and 16,000 characters for all 200 questions. The same selected slots enter five arms. Each new arm uses the local parser. The two switches permit resolving years and retaining qualified plans independently. A detected condition blocks unconditional use even when display is off. A qualified plan is a separate lead and cannot by design authorize numeric output. This tests its availability and isolation. The [follow-up](../../../scripts/ledger-first/qualified_follow.py) tests retrieval by a definite date phrase at the selected slot. It checks the returned date and prerequisite text against the parsed source. No search outside the context.

The [fictional scenario](../temporal-agreement/methods.md) reuses the [checked minute readings](../temporal-specialists/methods.md) and the same three candidate vehicles. All four new configurations check 20 reports at receipt and final evidence. These clock-only inputs are explicitly marked without a calendar date. The shared route and minute control runs once per cut. [Clocks](../temporal-stages/results/clocks.csv), [vehicle controls](../temporal-bindings/results/vehicles.csv) and [delays](../temporal-fact-times/results/delays.csv) match their earlier files byte for byte.

## Evidence rules and limits

The [parser](../../../scripts/ledger-first/qualified_rules.py) requires an explicit local pattern. It preserves ordinals and numbers, can omit purpose modifiers and permits a role title as a query reference. The title alone cannot unify two differently named doctors for year transfer. A unique matching completed action can repair a prior question role outside revision questions. This English grammar is deliberately narrow. Purpose differences, ambiguous titles and elapsed time versus planned time need further review. Ready counts reflect matching checks, not an independent semantic judgment.

A candidate year comes only from another available turn with an explicit valid date. It must agree on scope, normalized event, role, month and day, with distinct wording and no condition. All eligible years must agree. No inferred year is reused. Explicit years survive as stated. Different wording does not establish independent human sources. The implementation rejects some relay cues but cannot identify every paraphrase or distinguish every recurrence. Cutoffs bound available reports, not event dates.

The [nine Lean theorems](../../../evidence/identity/Qualified.lean) cover preservation, provenance, agreement, disagreement, eligibility bounds, absent evidence, qualified schedules and abstention for conditions or missing years. The final [axiom inventory](qualified-final.txt) includes an explicit disagreement corollary beyond the [first eight](qualified.txt). Keys, valid dates, source wording, conditions and roles are inputs to the proof. It cannot validate the text interpretation. [Constructed tests](../../../scripts/ledger-first/test_qualified.py) include a leap day, conflicting years, relays, conditions, changed actors and temporal cutoffs. After freezing, tests exposed title conflation, repeated wording with a different trailing question, “had planned” as an occurrence and “need to … on” as a deadline. Repairs preserved every frozen file.

Lean and Python agreed on 3,386 date and schedule checks including repeated arms and 1,040 [typed interval requests](../../../evidence/identity/FactTimes.lean) including 40 fictional intervals. The [graph compiler](../../../scripts/ledger-first/fact_times_graph.py) runs against fresh isolated embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instances with temporal epochs, typed facts and revision links. It checks each computed gap against Python. Conditional evidence is stored separately from answerable facts. Four conditional edges were read back. A separate constructed year transfer exercised the corroboration edge. No real transfer occurred. No performance inference.

## Scoring and replay

The [scorer](../../../scripts/ledger-first/qualified_score.py) verifies the frozen files before reading references. Source comparisons use 195 ordered mappings. Day compatibility admits absent years. The [strict day and week grammar](../../../scripts/ledger-first/hint_duration.py) reads the first rubric item for all 200 questions. The exploratory parser changes only the introductory verb. No partial credit. The [paired interval](../../../scripts/ledger-first/competing_audit.py) resamples conversations 10,000 times with seed 20261218 and counts exact answers with both mapped dates. The two rubric versions score the same predictions. All nine diagnostic cases informed development. No independent holdout.

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 for ledgerprobe and Lean 4.23.0. The linker reported duplicate -lobjc. Set SCRATCH_ROOT to the prior private inputs and use the [replay](../../../scripts/ledger-first/replay-qualified.sh).

```bash
bash scripts/ledger-first/replay-qualified.sh "$(mktemp -d)/study"
```

Validation rebuilt the preceding study separately and supplied its directory as the optional second argument. The repeat used that same build with fresh databases and compared all outputs byte for byte. Frozen hashes for reused files refer to the linked earlier results. Full reproduction requires the private cached readings.
