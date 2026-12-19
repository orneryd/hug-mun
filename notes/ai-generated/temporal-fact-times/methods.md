# AI-generated methods · Typed temporal facts

Codex · 19 December 2026 · Development comparison with post-score repairs · Independent review pending

[Results](README.md) · [Plan](protocol.md) 083e17a · [Primary freeze](results/frozen.csv) 5aac625 · [Diagnostic plan](audit-plan.md) d6b9740 · [Fixtures](examples.csv) f1a2696 · [Repair plan](revision.md) 739e12c · [Follow-up freeze](amended/frozen.csv) 3b90546. Code links identify orneryd/hug-mun 00b4223.

## Inputs and separation

Checked locally 19 December 2026. Reproduce [stage selection](../temporal-stages/methods.md) at 5605371, including the [distinct-slot baseline](../temporal-stages/results/plain.csv), [BEAM and BEAM-10M versions, hashes and licenses](../beam-full/methods.md), [corrected-v1](../temporal-coverage/README.md), [parallel contexts](../temporal-parallel/methods.md), [fictional routes](../temporal-agreement/methods.md) and [checked clocks](../temporal-specialists/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No real incident records or fresh inference. The earlier frozen gpt-6-luna [question spans](../temporal-actions/methods.md) and [assertion pointers](../temporal-reconstruction/methods.md) retain their original prompts and decoding settings.

The [trial](../../../scripts/ledger-first/fact_times_trial.py) checks passage hashes and budgets. No extra raw turns, hints from references or cross-question evidence enter selection. Prior outputs are already evaluated. Each new pass freezes predictions before its [scorer](../../../scripts/ledger-first/fact_times_score.py) reads references. The known example was reviewed before this work. The follow-up reuses all cases.

## What the code verifies

The [parser](../../../scripts/ledger-first/fact_times.py) scans the existing masked source windows independently of the question. An explicit local deadline or scheduling phrase supplies a typed claim. The date comes from the existing calendar parser. The word TARGET stands for one date. A distinct action and a constraint can refer to the same date. For this comparison a typed constraint takes precedence in its own window. Other occurrence and decision dates still require the [preceding verifier](../temporal-bindings/methods.md). There is no source of calendar report time in the BEAM arm. Reporting turns order the available evidence. Fictional reporting minutes are independently available.

Question text within the saved Luna span determines the requested relationship with the prior role as a hint. Planned or deadline readings require explicit cues. Claims must support the requested terms and ordinal, when present, and have a unique match within the available context. The [claim table](amended/claims.csv) uses the one-based masked input number. Earlier action slot identifiers map to it by integer division by two. A row represents a context-local candidate. Repeated rows across questions are not corroboration.

A revision cue plus a single compatible earlier live claim with the same topic and role can propose a successor. Different explicit ordinals or competing qualifiers block the link. Both dates must be complete and different. The two stored revision links are the same report pair appearing in two contexts. This is a lexical identity heuristic and can conflate similar events or miss paraphrases. Conditional language and cancellations are checked locally. A later undated cancellation does not automatically withdraw an earlier date. Uniqueness is limited to the visible evidence.

The [graph adapter](../../../scripts/ledger-first/fact_times_graph.py) writes role-specific edges from statements to time facts in fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instances. A temporal epoch is scoped to a question, revision track and role. The successor starts at the reporting turn that ends its predecessor's validity. The generated Cypher selects two typed edges and, for revisions, requires a SUPERSEDES traversal. It checks report visibility and computes the absolute day or minute difference, including zero. It allows historical endpoints intentionally. The independent control receives no revision authorization. Eligibility, semantic matching and uniqueness are Python inputs to the query. A separate [snapshot test](../../../scripts/ledger-first/role_epochs.py) checks temporal overlap rejection, conflict preservation and db.temporal.asOf on [constructed history](results/history.csv). No live database changes.

The [eight Lean theorems](../../../evidence/identity/FactTimes.lean) check exact role agreement, absence of promotion to an occurrence, missing values, report cutoffs, ambiguity, scope, ordering of a revision, abstention and arithmetic. [Axiom inventory](fact-times.txt). The proofs assume valid inputs, consistent units within a scope and faithful identity and support flags. They do not prove the parser or database. Each run compares 400 BEAM requests and 40 fictional clock requests against Lean and checks the graph result against the same arithmetic. The synthetic [unit tests](../../../scripts/ledger-first/test_fact_times.py) and [additional contrasts](../../../scripts/ledger-first/fact_times_audit.py) supply their own inputs.

## Scoring and reproduction

The scalar route handles a single “how many days” or “how many weeks” difference with between or from. The code scores absolute differences in days. It does not answer every phrasing, a signed change or multipart questions. All 200 questions are retained. Source comparisons use the prior 195 ordered mappings and day compatibility admits missing years. Exact agreement uses the [prior exact day and week parser](../../../scripts/ledger-first/hint_duration.py), both original and three-edit sensitivity rubrics. The [paired bootstrap](../../../scripts/ledger-first/competing_audit.py) uses 10,000 conversation resamples with seed 20261218. The diagnostic is conditional on prior source and day success. No independent judge or holdout.

The [replay](../../../scripts/ledger-first/replay-fact-times.sh) requires the pinned private snapshots under SCRATCH_ROOT and the prior environment on PATH. Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 and Lean 4.23.0. The linker warns about duplicate -lobjc.

```bash
bash scripts/ledger-first/replay-fact-times.sh "$(mktemp -d)/study"
```

The wrapper rebuilds the prior study and compares every result file. The validation run started the previous stage replay separately and continued with --resume-stages in that fresh directory. Unchanged follow-up files are stored once. The earlier [clock](../temporal-stages/results/clocks.csv) and [vehicle](../temporal-bindings/results/vehicles.csv) controls remain at their original paths.
