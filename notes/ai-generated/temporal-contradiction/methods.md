# AI-generated methods · Comparing contradictions inside retrieved passages

Codex · 19 December 2026 · Local development replay · Independent review pending

[Results](README.md) · [Pre-scoring protocol](protocol.md) d094953 · [Prediction manifest](results/frozen.csv) 25a10c6 · Scoring, audit and replay a490b98. Software links below identify orneryd/hug-mun at a490b98. Local sources checked 19 December 2026.

## Evidence and controls

Rebuild the [prior guarded study](../temporal-reconsider/methods.md) at a8789e7. Reuse its [guarded selections](../temporal-reconsider/guarded/selections.csv), [open alternatives](../temporal-reconsider/results/selections.csv), [ordered contexts](../temporal-requery/protected/retrieval.csv), [input hashes](../temporal-requery/results/inventory.csv), [cached Luna spans](../temporal-actions/methods.md) and [source readings](../temporal-reconstruction/methods.md) with their recorded prompts and settings. [BEAM and BEAM-10M versions, licenses and hashes](../beam-full/methods.md) · [Three-edit overlay](../temporal-coverage/README.md). Derived BEAM annotations retain CC BY-SA 4.0. No new inference or judging.

The [trial](../../../scripts/ledger-first/contradiction_trial.py) checks ordered passage hashes and character costs including headers for every question. Per-question caps stay fixed within 24 turns and 16,000 characters. The trial reuses the second lookup without another search. Each trial starts with the same guarded selections. The alternative veto diagnostic inspects the earlier open proposal separately. It does not rerank the remaining candidates.

## Comparison rules

[Field extraction and decisions](../../../scripts/ledger-first/contradiction.py) use one query endpoint span and the local clause containing the masked source date. Skip some ambiguous, negative, conditional and interrogative readings. Require one matching normalized action before attaching people, objects, sites, identifiers, ordinals or dates. The strict arm uses a small vocabulary of object and venue types, identifiers within the same category, first through third, and explicit day and year where comparable. A missing year is unknown. A site or object type need not be exclusive in real descriptions. A home can contain an office. These comparisons are hypotheses.

The role arm additionally rejects a known difference in time roles, even without a shared action. The name sensitivity arm adds different capitalized names in the same grammatical position, allowing literal local AKA links. Names can be aliases and positions are approximate. These policies are diagnostic.

When an unlocked incumbent conflicts, consider positively supported alternatives outside both original date windows. Require [prior lexical support](../../../scripts/ledger-first/reconsider.py) and either a [structured match](../../../scripts/ledger-first/qualified_rules.py) or the action plus an agreeing person, venue, object, identifier, day or ordinal. Only one surviving alternative permits replacement. Withhold on zero or multiple survivors. Withdraw colliding proposals. Preserve prior empty slots, verified choices and revision protection. No candidate receives another's verification. Assertion identifiers follow the [prior encoding](../temporal-reconsider/methods.md) and can be local to one question.

A synthetic test found that the initial parser compared dates when the source role was unknown. Requiring equal known roles corrected that case before scoring. The initial and corrected prediction manifests matched byte for byte. [Five constructed tests](../../../scripts/ledger-first/test_contradiction.py) include a bike repair with one matching location and a second possible repair at the same location.

## Verification and scoring

[Eight Lean theorems](../../../evidence/identity/Contradiction.lean) cover missing or equal fields, evidence for a veto, protected choices, removal, replacement, ambiguity and collisions. [Four more](../../../evidence/identity/ReportChoice.lean) cover an unavailable required clock, unique issuance, multiple survivors and an empty set. [Axioms](contradiction.txt) · [Report axioms](report-choice.txt). The model assumes correct field alignment, support, alias comparisons, clock availability, candidate construction and protection flags. It cannot prove the text parser, travel estimates or real-world identity correct.

Lean and Python agreed on 800 endpoint pairs, 160 fictional candidate groups, 160 fictional assignments, 1,028 date and schedule checks and 800 typed requests. The [temporal query](../../../scripts/ledger-first/fact_times_graph.py) ran against fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instances. Cypher matched the computed interval or abstention for every request. No changes to NornicDB.

The [scorer](../../../scripts/ledger-first/contradiction_score.py) verifies the manifest before loading references. Five unmapped questions stay in the duration panel. Source and [day compatibility](../../../scripts/ledger-first/attach_score.py) use 390 ordered positions with missing years allowed. The 19 partial-year pairs were selected for previous success. [Paired intervals](../../../scripts/ledger-first/competing_audit.py) use 10,000 conversation resamples with seed 20261218. Identical outputs have zero observed variation. Both rubric views score the same predictions against the first rubric item with the [existing grammars](../temporal-qualified/README.md). The [post-score audit](../../../scripts/ledger-first/contradiction_audit.py) counts the first unavailable comparison and individual field coverage. No decisions changed after scoring. Earlier exposure to the examples and narrow field vocabularies limit inference.

## Fictional reports

Use [20 authored reports](../temporal-agreement/reports.csv), [reference sightings and travel times](../temporal-agreement/map.json), [cached fragments](../temporal-actions/results/routes.csv) and the checked observation clocks from the [specialist study](../temporal-specialists/methods.md). Only anchors received by each cutoff enter the comparison. At most three vehicles compete. Compare known plate positions and require one [feasible minute](../../../scripts/ledger-first/requery_reports.py) within one minute of observation, no later than receipt, consistent with all visible anchors for that vehicle. A missing clock or location prevents a travel-dependent answer. Plate-only can still issue. Score 18 distinct origins at each cutoff. Withheld includes missing information, incompatible evidence and multiple survivors. Report descriptive counts only for this single fictional scenario. Unchanged [vehicle control](../temporal-bindings/results/vehicles.csv) stored once.

## Replay

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 for the probe and Lean 4.23.0. Set SCRATCH_ROOT to the private cache documented by the prior studies and run the [wrapper](../../../scripts/ledger-first/replay-contradiction.sh).

```bash
bash scripts/ledger-first/replay-contradiction.sh "$(mktemp -d)/study"
```

The recorded run rebuilt the prior pipeline separately and passed its directory as the optional second argument. That build warned about duplicate -lobjc. Two clean replays matched all study tables byte for byte. The final replay included the additional bike test.
