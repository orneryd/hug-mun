# AI-generated methods · Independent evidence and candidate intersections

Codex · 19 December 2026 · Exploratory · Independent review pending

[Report](README.md) · [Plan](protocol.md) 9f09326 · [Prediction freeze](results/frozen.csv) 2235a38 · [Scorer](../../../scripts/ledger-first/origin_score.py) 11c4ce3. Software links identify orneryd/hug-mun at these commits. Local sources checked 19 December 2026.

## Scope

Start with the [precision study](../temporal-precision/methods.md) at 6b822e8, its [fixed decisions](../temporal-precision/results/decisions.csv), [ordered contexts](../temporal-requery/protected/retrieval.csv), [checksums](../temporal-requery/results/inventory.csv), [BEAM authors and license](../beam-full/methods.md) and [three-edit sensitivity overlay](../temporal-coverage/README.md). Retain CC BY-SA 4.0 for derived BEAM annotations. Reuse all previous Luna identity, claim and scope pointers with their original settings. No further retrieval, inference, grading calls or API cost. These data have been examined repeatedly.

## Rules

[OriginIntersection](../../../scripts/ledger-first/origin_intersection.py) filters a target’s candidate list through each usable observation. The origin must be known and different from the target origin. A peer must be active, firsthand, linked and differently worded. No recursive propagation or confidence votes. Repeating the same constraint cannot narrow twice. Different constraints from one peer origin can still restrict possibilities. Report IDs, wording differences and source names cannot establish real independence on their own.

[Eleven Lean theorems](../../../evidence/identity/OriginIntersection.lean) include ignoring ineligible reports, idempotence, membership in all supporting sets, monotonicity on removal and conditions for replacement. The supplied author and owner must agree for a live earlier record. A typed correction appends a replacement and retires the referenced report in a replayed view. A withdrawal retires the report alone. [Axiom inventory](origin-intersection.txt). Python matched Lean on 1,931 intersections, including empty comparisons, and 12 revision decisions. Neither parsing nor real-world independence follows from these proofs.

[The BEAM trial](../../../scripts/ledger-first/origin_trial.py) reuses the [precision graph](../../../scripts/ledger-first/precision_trial.py). NornicDB reads the claim and precision fields and runs the temporal queries in an isolated embedded database at [a9ac4314e082](../../../evidence/go.mod). Python handles attribution, comparisons and intersections. Candidate mentions must support the question through an aligned action and overlapping identifying field without a veto. A selected ambiguous mention requires the existing safety checks and a grounded requested role. A different turn with compatible identity and grounded role can restrict its possible dates. Unknown dates stay possible. A unique surviving date must equal the full selected date. The different-wording policy adds a lexical distinction. The strict policy also uses the [earlier attribution parser](../../../scripts/ledger-first/provenance.py), assigning ordinary first-person reports to one narrator. No identity or date was promoted by these policies.

[Scoring](../../../scripts/ledger-first/claim_links_score.py) checks frozen hashes first. The 195 questions with mapped sources contribute 390 positions. All 200 predictions enter both [duration grammars](../../../scripts/ledger-first/contradiction_score.py). The [10,000 conversation resamples](../../../scripts/ledger-first/competing_audit.py) at seed 20261218 give [zero observed change](results/paired.csv) because no decisions changed. No inference about unseen accuracy follows.

[Route comparison](../../../scripts/ledger-first/origin_routes.py) uses the [fictional reports](../temporal-agreement/reports.csv), [map](../temporal-agreement/map.json), [prior range policy](../temporal-precision/results/routes.csv) and [offsets](../temporal-precision/results/offsets.csv). Recompute peers at each target cutoff from raw candidate sets using only received reports and anchors. Retain the three vehicles and prior plate budget. Require the same reported landmark and overlapping clipped time windows. Detail means two or more aligned visible plate symbols with no disagreement, or a shared lane deviation cue. The color variant rejects differing single color terms. These fixture-specific heuristics were designed with the stories in view. [Origin keys](../temporal-agreement/routes-key.csv) are for scoring only. A mixed link includes a different keyed vehicle. Exclusion counts an assessed pool missing the keyed vehicle. The [previous control tables](../temporal-qualifier-scope/results/sightings.csv) and [vehicle control](../temporal-bindings/results/vehicles.csv) are stored once.

## Replay

Apple silicon macOS, Lean 4.23.0, Python 3.12.16, NumPy 2.5.5, Go 1.27.4. Set SCRATCH_ROOT to the previous private cache.

```bash
bash scripts/ledger-first/replay-origin-intersection.sh "$(mktemp -d)/study"
```

The recorded run rebuilt the [previous pipeline](../../../scripts/ledger-first/replay-precision.sh) separately and passed its verified directory as the [wrapper’s](../../../scripts/ledger-first/replay-origin-intersection.sh) optional second argument. The linker warned about duplicate -lobjc. Fourteen prior focused tests and the new constructed cases passed. A fresh offline replay matched every table byte for byte.

## Early evidence follow-up

[Plan](early-plan.md) c372b80 · [Diagnostic](../../../scripts/ledger-first/origin_early.py) and [frozen decisions](early/distinct.csv) 36ad88d. Inspect the same identity candidates before requiring a grounded selected role. Count positions with at least one candidate passing each condition. A peer must come from another turn. Related mentions share a canonical action and at least one identifying field without a veto. Date compatibility requires the same month and day with no conflicting explicit years. The attribution check requires different known observers and wording. Neither related wording nor a shared day grants answer credit. Full predictions, original intersections and claim decisions matched the primary study byte for byte.

For plates, first require the detail policy. Where no shared motion cue exists, count the registered vehicles agreeing on every shared visible character at the cutoff. Require exactly one. Constructed checks include a shared prefix, a distinguishing fragment and incompatible characters. Using the same verified precision directory and the primary Lean build, run the [follow-up replay](../../../scripts/ledger-first/replay-origin-early.sh) from the repository root.

```bash
export LEAN_PATH="$primary/build"
bash scripts/ledger-first/replay-origin-early.sh "$(mktemp -d)/early" "$precision"
```

Here primary is the primary replay directory and precision its prior study directory. All follow-up tables reproduced byte for byte. The additional run compared 2,009 typed intersections including controls and the unchanged primary inputs against Lean. The plate selectivity predicate itself is tested in Python.
