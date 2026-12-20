# AI-generated methods · Event replacement and retention

Codex · 19 December 2026 · Development comparison · Independent review pending

[Report](README.md) · [Plan](protocol.md) 237aee3 · [Frozen decisions](results/frozen.csv) 833b869 · [Exploratory plan](guard.md) 3e4c5e6 · [Follow-up freeze](guarded/frozen.csv) 3d977dc · Software links identify orneryd/hug-mun f3e9a0d. Local sources checked 19 December 2026.

## Inputs

Reproduce [the protected second search](../temporal-requery/methods.md) at 3c0b52e. Use the [question arm](../temporal-requery/protected/retrieval.csv), [conversation checksums](../temporal-requery/results/inventory.csv), [BEAM and BEAM-10M versions, hashes and licenses](../beam-full/methods.md), [three-edit sensitivity overlay](../temporal-coverage/README.md), [previous assertion slots](../temporal-stages/results/plain.csv), [Luna question spans](../temporal-actions/methods.md) and [cached source readings](../temporal-reconstruction/methods.md). Prior prompts and settings apply. Derived BEAM annotations retain CC BY-SA 4.0. No new model or judge calls.

For each of 200 questions the [trial](../../../scripts/ledger-first/reconsider_trial.py) checks the same ordered passage hash and the actual number of characters including headers. The evidence is unchanged across arms. Each context stays within the original per-question limits and at most 24 turns and 16,000 characters. Reconsideration uses the existing second lookup. It performs no third retrieval. Newly retrieved dates can compete through deterministic parsing without fresh model annotations.

## Choosing and checking

[Candidate scoring](../../../scripts/ledger-first/reconsider.py) compares the query with the local clause around a masked date. It considers up to 20 preceding and nine following words. Reject explicit incompatible time roles, missing requested ordinals and some negated, uncertain, conditional and interrogative readings. Check nearby subjects and participant roles when an action matches. Unknown actors and time roles can remain provisional. Matching terms earn one point each, with an extra point for long or numeric terms. Action agreement earns two, actor agreement one, time role agreement two and a match under the previous structured parser three. Require at least three points. These are heuristic weights.

A challenger needs a unique highest score and a margin of two over the existing choice. Keep old verified choices and revision questions. Exclude both old date windows from challengers and roll back a collision between simultaneous proposals. The added-only arm compares competitors among new passages. The open arm compares all final passages. Zero denotes absence. A provisional choice may remain when a stronger alternative is unavailable.

The initial run stopped on 500K-32-2 and 1M-26-1. Two actions shared one date window in each question. The corrected run preserves both original assertion IDs and checks that neither shared window produces a verified gap. Original IDs use twice the date-window number plus a zero-based action index. A new deterministic nomination uses the first position for its window. IDs for windows outside the cached inventory are local to the question. They do not establish shared identity across questions.

A changed selection clears the prior usability flag. [Independent source checks](../../../scripts/ledger-first/requery_trial.py) rerun the [year and condition rules](../temporal-qualified/methods.md). A score never supplies a date or authorizes a numeric answer. [Typed Cypher queries](../../../scripts/ledger-first/fact_times_graph.py) in fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instances enforce interval requirements. The guarded follow-up replays the sealed open proposals. Retain an existing selection unless verification passed on its exact challenger. Allow provisional fills and recheck the resulting pair.

The [seven decision theorems](../../../evidence/identity/Reconsider.lean) cover protected choices, evidence, margins, ties, collisions, distinct decisions and nontransfer of verification. The [three retention theorems](../../../evidence/identity/Retention.lean) cover vacancies and replacement with or without verification. [First axiom audit](reconsider.txt) · [Second audit](retention.txt). The proofs assume that inputs such as visibility, ranked scores, source identity and verification flags are accurate. They do not validate language understanding or prove that Cypher implements the model. Lean and Python agreed on 1,240 primary and 840 follow-up selection decisions including fictional sightings, 440 retention checks, 1,271 date checks and 1,000 typed interval requests. The database reproduced all computed gaps and abstentions. [Constructed cases](../../../scripts/ledger-first/test_reconsider.py) include tied dates, conflicting actors, shared windows and stale verification.

## Scoring and fictional reports

The [scorer](../../../scripts/ledger-first/reconsider_score.py) checks the prediction manifest before reading reference groups and rubrics. Five questions without mappings remain in duration scoring. Endpoint scoring counts 390 ordered positions across 195 questions. An endpoint must select a mapped source and a [compatible day](../../../scripts/ledger-first/attach_score.py). Missing years remain compatible. This metric cannot certify unique real-world event identity. The paired bootstrap uses [10,000 conversation resamples](../../../scripts/ledger-first/competing_audit.py) with seed 20261218. The 19 partial pairs were selected for prior success. Both rubric views share predictions. The strict and expanded parsers evaluate the first rubric item. No held-out or independent validation.

For [20 fictional sightings](../temporal-agreement/reports.csv), initialize an unverified identity only when the [raw fragment](../temporal-actions/results/routes.csv) fits one tag visible at receipt. Apply the [previous checked pool](../temporal-requery/results/reports.csv) at receipt and final evidence with at most three candidates. Equal scores preserve uncertainty. A unique checked candidate can replace a tentative identity. Only checked singleton agreement authorizes an assignment. The previous arrival lead is carried into the final cut, never into other reports as independent support. Compare against the prior checked control and score 18 independent origins. Unchanged sighting, dispatch and [vehicle control](../temporal-bindings/results/vehicles.csv) files are stored once. No real reports or operational claims.

## Reproduction

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 for the probe and Lean 4.23.0. The prior build warned about duplicate -lobjc. Set SCRATCH_ROOT to the pinned private cache and use the [replay wrapper](../../../scripts/ledger-first/replay-reconsider.sh).

```bash
bash scripts/ledger-first/replay-reconsider.sh "$(mktemp -d)/study"
```

The validation run rebuilt the earlier pipeline separately and used its directory as the optional second argument. All primary and exploratory output tables matched byte for byte.
