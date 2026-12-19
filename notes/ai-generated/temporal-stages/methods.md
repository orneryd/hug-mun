# AI-generated methods · Separating action stages from time roles

Codex · 19 December 2026 · Offline comparison on exposed questions · Independent review pending

[Results](README.md) · [Primary protocol](protocol.md) 8d1de1a and [freeze](results/frozen.csv) c90fb88 · [Sensitivity plan](extension.md) fe63365 and [freeze](results/sensitivity.csv) cbeab9c · [Follow-up](distinct.md) 32bdcc5 and [freeze](results/control.csv) f3db76f. Software links identify orneryd/hug-mun beaa301. Inputs checked locally on 19 December 2026 against f5867c2.

## Reused evidence

The [preceding study](../temporal-bindings/methods.md) supplies the speaker normalization, ordered source evaluation, indexed action slots, verification and private snapshot requirements. See [BEAM and BEAM-10M versions, licenses and data hashes](../beam-full/methods.md), [corrected-v1 edits](../temporal-coverage/README.md), [frozen parallel retrieval](../temporal-parallel/methods.md), [literal question readings](../temporal-actions/methods.md) and [masked source readings](../temporal-reconstruction/methods.md) for prompts, model settings and limitations. Derived BEAM annotations retain CC BY-SA 4.0. Reuse gpt-6-luna pointers without inference, paid judging or changes to retrieval. The two rubrics score the same choices. No real incident data.

## Selection

The [trial](../../../scripts/ledger-first/stage_trial.py) replays the previous comparison, verifies input and output hashes and reproduces the earlier tie-break choices for all 200 questions. It reads 1,740 provisional slots through 200 context-restricted queries on fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) databases. The earlier [day graph](../../../scripts/ledger-first/parallel_trial.py) contains 28 complete day nodes and three PRECEDES links across contexts. Incomplete years stay incomplete.

The [stage rules](../../../scripts/ledger-first/stage_rules.py) combine a small normalized action vocabulary with the temporal role of occurrence, decision, plan or deadline. Candidate pairs must be visible together within one scope. Compare only different slots with the same nonempty object head and different stages. Require a shared named or speaker participant, or another shared term of at least four characters or a number. Veto incompatible ordinals and conflicting known participants in the same role. Terms and roles are approximate. Distinct slots do not guarantee distinct real events. Different objects can have the same head.

The source-only builder checks 556 pairs, writes directed POSSIBLE_SAME_EVENT edges in slot order, queries them back and compares every edge. Ranking treats the relation as symmetric. A link carries neither chronology nor a transferred date. Ingestion only considers the union of previously selected windows. No unselected passage enters a question. No engine performance claims.

Stage ranking adds two lexical points for a matching action family and time role, subtracts one for a known time-role mismatch, then uses the prior field count to break ties. Joint ranking maximizes the summed lexical score and then summed field count over distinct slots. Retain each side only when all maximizing pairs agree on that side. If one pool is empty, rank the other independently. A qualified link earns one point for the pair. Primary qualification requires both stages and both object matches. Sensitivity requires one matching stage with its object, or just the edge. The final control uses distinct pairs on unchanged baseline scores. All variants keep the same prior verification count including lower-ranked competitors.

The [scorer](../../../scripts/ledger-first/stage_score.py) validates the freezes before loading source groups, rubric answers or the fictional key. Across 200 questions 48 allow linked pairs, of which 47 have source mappings. [Oracle coverage](results/audit.csv) counts ordered combinations of distinct slots. A compatible date requires matching month and day, with no conflicting explicit year. In single-pair rows Boolean counts represent zero or one. Intervals use [10,000 paired conversation resamples](../../../scripts/ledger-first/competing_audit.py), seed 20261218, without multiplicity correction. Wins and losses count questions with increases and decreases in each metric. An increase in wrong selections is adverse. [Paired changes](results/paired.csv) · [Follow-up changes](results/plain_paired.csv). No held-out set.

## Fictional reports

Keep the [fictional map and reports](../temporal-agreement/methods.md), [checked observation clocks](../temporal-specialists/methods.md) and [checked plate columns](../temporal-actions/results/routes.csv) fixed. The trial uses the [travel rule](../../../scripts/ledger-first/agreement_routes.py) at receipt and after the last evidence. All anchors must be jointly feasible for one minute within a one-minute tolerance, capped by receipt. Only the central minute changes. The receipt control deliberately substitutes the report clock even for the unknown sighting. An empty feasible set is a conflict. Exactly one feasible vehicle permits an assignment. These are two cuts of one synthetic scenario. The earlier vehicle and activity control is replayed unchanged and stored [once](../temporal-bindings/results/vehicles.csv).

## Formal checks and replay

[Eight additional Lean theorems](../../../evidence/identity/Stages.lean) cover slot and stage separation, support and conflict, ownership of selected days, exclusion of plans and deadlines from occurrence arithmetic, dates on both sides, receipt visibility and a missing observation clock. [Axiom inventory](stages.txt) · [Synthetic tests](../../../scripts/ledger-first/test_stages.py). The proofs depend on the proposed fields and visibility flags. They do not establish semantic truth, correctness of the ranking or graph implementation. Python and Lean agreed on 556 candidate edges, 1,713 selected date decisions and 40 clock decisions. The prior verifier compared 3,718 field combinations and 656 selected pairs across variants. These counts include repeated decisions.

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 and Lean 4.23.0. With the prior environment on PATH and SCRATCH_ROOT pointing to the private snapshots, run the [offline reproduction](../../../scripts/ledger-first/replay-stages.sh) in a fresh directory.

```bash
bash scripts/ledger-first/replay-stages.sh "$(mktemp -d)/study"
```

The wrapper rebuilds the previous study, runs the proof checks and tests and compares all result tables byte for byte. The linker warns about a duplicate -lobjc flag. This audit covers research software only.
