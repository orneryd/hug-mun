# AI-generated methods · Separate assertions and coordinates

Codex · 19 December 2026 · Development comparison · Independent review pending

[Report](README.md) · [Plan](protocol.md) fb49a95 · [Primary freeze](results/frozen.csv) 48680d8 · [Exploratory protocol](stress.md) dc45ea7 · [Offset freeze](results/offsets.csv) 3baeb49 · [Replay](../../../scripts/ledger-first/replay-precision.sh) 6a65a4e. Software links identify orneryd/hug-mun at those revisions. Local source checks on 19 December 2026.

## Evidence

Use the [previous qualifier study](../temporal-qualifier-scope/methods.md) at 4c038a5 and its frozen gpt-6-luna [readings](../temporal-qualifier-scope/proposals.csv), [claims](../temporal-claim-links/proposals.csv), [identity pointers](../temporal-comparable/proposals.csv), [repeated temporal panel](../temporal-requery/results/inventory.csv) and [ordered passages](../temporal-requery/protected/retrieval.csv). See the [BEAM authors, release, checksums and license](../beam-full/methods.md) and [three-edit overlay](../temporal-coverage/README.md). Retain CC BY-SA 4.0 for derived BEAM annotations. Reuse saved model outputs with their original prompts and settings. No new API calls or judging. The [loader](../../../scripts/ledger-first/contradiction_trial.py) verifies context digests, ordered turns and per-question character budgets including headers. No further retrieval. Scores have been seen in development.

## Evidence rules

The [trial](../../../scripts/ledger-first/precision_trial.py) compares four policies on the same selected positions. Prior and boundary exactly reproduce the earlier combined and lexical decisions. Their occurrence count uses the earlier eligible occurrence link. The older study did not have a separate occurrence or site field. Its zeros for proximity, named places and approximate dates indicate missing representations.

Split and both evaluate occurrence separately from the date link. Split uses lexical rules on cached action, state, role and identity proposals. Both also requires the saved model action reading and rejects scope objections. The model must separately clear the date before using it. No policy uses the question to generate new source claims. Other roles retain their respective previous checks.

The [parser](../../../scripts/ledger-first/event_precision.py) requires a past action aligned to the proposed predicate in the local span. It screens for plans, questions, denial and alternatives. A time hedge immediately before the date can preserve an otherwise stated action. A consecutive place pointer with an appropriate preposition labels a site or a proximity relationship. The ordinary occurrence path requires a local on/at connector, usable evidence, an explicit year and day, plus the [existing identity, role and revision checks](../../../scripts/ledger-first/claim_links_trial.py). A year from a title or a report timestamp cannot supply the year. Previously verified facts remain by design. No newly proposed occurrence reached the final answer path.

Several English wording checks changed together. In particular, a loose action can survive when the older connector test fails. This comparison cannot attribute a gain solely to precision. The five named site readings have no independent geographic score. The [changed positions](results/changes.csv) support post-score inspection, including 100K-10-1a and 500K-28-2b with missing years, 100K-19-1b and 500K-33-2a with other requested roles, and 500K-11-2b with a postponed purchase.

In isolated embedded [NornicDB a9ac4314e082](../../../evidence/go.mod), the trial reads back 2,768 policy readings on 692 proposed occurrence claims through HAS_PRECISION. Token masking precedes completeness checks. The application restores the date completeness flag for each selection before evaluation. The [temporal graph queries](../../../scripts/ledger-first/fact_times_graph.py) run against accepted facts. Field classification and route feasibility run in Python.

## Scoring

The [scorer](../../../scripts/ledger-first/precision_score.py) checks prediction hashes through the [previous scoring pipeline](../../../scripts/ledger-first/claim_links_score.py). Mapped source and compatible day use the [existing criterion](../../../scripts/ledger-first/attach_score.py) allowing a missing year. Matching does not establish occurrence. Paired 95% percentile intervals use [10,000 conversation resamples](../../../scripts/ledger-first/competing_audit.py), seed 20261218. The [duration evaluator](../../../scripts/ledger-first/contradiction_score.py) includes all 200 predictions, including the five questions outside the two-endpoint mapping. No official score.

## Fictional route experiment

Use the [20 authored reports](../temporal-agreement/reports.csv), [map and available anchors](../temporal-agreement/map.json), [previous plates and controls](../temporal-qualifier-scope/results/sightings.csv) and [checked clock centers](../temporal-specialists/methods.md). The [origin key](../temporal-agreement/routes-key.csv) excludes two relays from scoring. The fresh control is a replay of earlier fresh extraction. No new model runs. Unchanged control tables are stored once under the prior study, including [fields](../temporal-qualifier-scope/results/fields.csv), [control cases](../temporal-qualifier-scope/results/controls.csv) and the [vehicle comparison](../temporal-bindings/results/vehicles.csv).

[Route policies](../../../scripts/ledger-first/precision_routes.py) parse the same report tokens against known landmark names. Exclude destinations and suspected relays. An ambiguous site or missing clock withholds assignment. One hop means a road in the fictional map, with no claim about real geographic distance. Approximate clock windows widen from ±1 to ±2 minutes and stop at receipt. Match visible tag symbols, then enumerate one common location and minute against all available anchors for each vehicle. Only a unique survivor permits assignment. The supplemented comparison uses prior supplemented plates and a fallback site, while still applying precision and relay checks. The prior checked policy remains the stronger control.

The [exploratory perturbations](../../../scripts/ledger-first/precision_stress.py) operate on extracted fields. They test feasibility logic separately from extraction. Site variants come from six reports and clock variants from two. Scores are descriptive and correlated. Narrow uses one site with ±1 minute. Wide expands only the perturbed dimension. Truth exclusion counts any candidate pool missing the keyed vehicle, including empty pools. A missing initialization stopped the first stress run before any table was written. The repaired comparison asserts that each narrow pool is a subset of its widened pool.

## Formal checks and replay

[Lean model](../../../evidence/identity/EventPrecision.lean) · [Axiom inventory](event-precision.txt) · [Tests](../../../scripts/ledger-first/test_event_precision.py). Ten theorems cover coordinate independence, missing precision, lack of an asserted event, common witnesses, widening and adding an anchor. They assume the supplied fields and feasibility flags. They do not prove that a model understood a sentence, that a map is accurate or that an identity is true.

Python matched Lean on 288 constructed combinations, 2,768 graph readings, 392 selected claim readings across policies, 616 primary and 216 exploratory vehicle feasibility checks. The [assignment rule](../../../evidence/identity/ReportChoice.lean) separately checked 240 primary and 76 exploratory outputs. Fourteen focused tests passed.

Apple silicon macOS, Lean 4.23.0, Python 3.12.16, NumPy 2.5.5 and Go 1.27.4. Set SCRATCH_ROOT to the previous private evidence cache.

```bash
bash scripts/ledger-first/replay-precision.sh "$(mktemp -d)/study"
```

The recorded run rebuilt the previous pipeline separately and used the verified directory as optional second argument. The prior linker warned about duplicate -lobjc. The primary replay and the expanded replay with offsets each matched all archived outputs byte for byte.
