# AI-generated methods · Scope of uncertainty

Codex · 19 December 2026 · Local development experiment · Independent review pending

[Report](README.md) · [Protocol](protocol.md) 6abff23 · [Prediction freeze](results/frozen.csv) be92fb9 · [Scoring and replay](../../../scripts/ledger-first/scope_score.py) ac9b515. Software links refer to orneryd/hug-mun at these revisions. Local sources checked 19 December 2026.

## Design

Start from the combined arm of the [claim study](../temporal-claim-links/methods.md) at 723e936, including its [event selections and roles](../temporal-claim-links/results/decisions.csv), [masked claims](../temporal-claim-links/proposals.csv), [identity fields](../temporal-comparable/proposals.csv), [fixed ordered retrieval](../temporal-requery/protected/retrieval.csv), [data hashes](../temporal-requery/results/inventory.csv), [BEAM source and license](../beam-full/methods.md) and [correction overlay](../temporal-coverage/README.md). Retain CC BY-SA 4.0 for derived BEAM annotations. This panel has been examined repeatedly. Scores are descriptive.

The [trial](../../../scripts/ledger-first/scope_trial.py) checks a complete replay of the previous decisions. The [context loader](../../../scripts/ledger-first/contradiction_trial.py) verifies ordered passage hashes and per-question caps including headers, up to 24 turns and 16,000 characters. No new retrieval. Preprocessing adds inference tokens outside this evidence budget. The baseline reuses prior Luna fields. “Boundary” means no additional model output is needed at this step.

[Twenty constructed controls](controls.csv) give the verifier a deliberately broad stated repair proposal, even for the negatives. Odd IDs assert a repair on the target day. Even IDs do not license that conclusion. They stress the scope check, including a multi-sentence proposal. They do not test extraction from scratch.

## Model pass

[Prompt, inventory and validation](../../../scripts/ledger-first/scope_luna.py) · [Request runner](../../../scripts/ledger-first/comparable_luna.py) · [Settings](../../../scripts/ledger-first/leads_luna.py) · [Meter](../../../scripts/beam-full/api.py).

Fresh gpt-6-luna, default service, reasoning disabled, maximum 244 output tokens, no seed or sampling override. Each request contains one numbered window and pointers. BEAM windows use TARGET and OTHER in place of dates and include up to 64 lexical tokens on either side. The model receives the proposed action, predicate, connector and role. No benchmark question or grading key accompanies the source. Up to six cue and governor pairs per reading. First request validated before up to 14 concurrent single-input calls.

2,248 claims yielded 2,247 distinct source inputs. Add 20 fictional and 20 control inputs. All 2,287 calls returned schema-valid outputs in 2,287 attempts. [Proposals](proposals.csv) SHA-256 `1f4266a1eeb753bf79b3fe538fa8971b2565ef9b0ea93f203fdb2f27b75ea1d6`. Replay recomputes input and request hashes. [Local estimate](usage.json) USD 0.292345 against USD 1 for this pass, approximately USD 33.12 cumulative against USD 50 using the previous conservative estimate. Actual billing unavailable. No paid grading.

## Decision rules

The [scope parser](../../../scripts/ledger-first/qualifier_scope.py) protects the proposed action through the target. It trims across punctuation and recognized separate subjects and predicates. Conditions and questions can prevent separation. It reuses the [claim parser](../../../scripts/ledger-first/claim_links.py) for the projected span. Boundaries and lexical tests are English heuristics. A missing cue or an incorrect parse can still produce an error.

1. Prior uses the unchanged clause rule.
2. Boundary checks for remaining cues inside the local assertion. An unresolved cue blocks both fields.
3. Luna shares the projected clause and requires a covering model span, clear action and clear date. A modifier assigned elsewhere requires both pointers before the span or both after it. This positional check is weaker than semantic proof.
4. Both requires acceptance by 2 and 3. Luna and Both yielded identical panel decisions. Their checks share evidence.

[QualifierScope.lean](../../../evidence/identity/QualifierScope.lean) proves nine properties conditional on supplied fields, including field isolation, noninterference for witnessed separate qualifiers, rejection of unresolved modifiers and agreement for joint acceptance. A date objection leaves the action free of that objection. Verification of the dated claim still requires both fields. [Axiom inventory](qualifier-scope.txt) · [Checker](../../../evidence/identity/check-qualifier-scope.sh). Python and Lean agreed on 2,268 pairs including the controls. This establishes neither language understanding nor correctness of the database.

The [graph loader](../../../scripts/ledger-first/claim_links_graph.py) and trial read back 2,240 local event mentions, 2,248 claims and 1,464 model modifier links, including provisional ones. The initial assertion comparing two orders failed before scoring. Sorting by event mention then claim key reproduced the original graph order. Hug-Mun evaluates scope in Python. The [temporal queries](../../../scripts/ledger-first/fact_times_graph.py) use isolated embedded [NornicDB a9ac4314e082](../../../evidence/go.mod). Modifier links preserve evidence for inspection. They do not independently promote facts. All policies retain earlier verified dates by construction.

## Scoring and diagnostics

[Scorer](../../../scripts/ledger-first/claim_links_score.py) checks the freeze before examining references. Five unmapped questions remain in the 200-question [calendar evaluation](../../../scripts/ledger-first/contradiction_score.py). The [source and day test](../../../scripts/ledger-first/attach_score.py) allows one missing year. Requested role uses the frozen question reading. A source match cannot prove that the question was interpreted correctly. [Paired intervals](../../../scripts/ledger-first/competing_audit.py) use 10,000 conversation resamples, seed 20261218. Identical predictions yield no observed variation.

The [exploratory audit](../../../scripts/ledger-first/scope_audit.py) takes the furthest surviving candidate per blocked position. It looks for 1900–2099 tokens within twelve words of TARGET and checks for a full date on the same month and day in a different selected turn. It neither validates those leads nor fills any year.

For the [fictional reports](../temporal-agreement/reports.csv), hold the [clock](../temporal-specialists/methods.md), [anchors and travel bounds](../temporal-agreement/map.json) and [checked characters](../temporal-actions/results/routes.csv) fixed. New site and fragment readings can veto earlier [literal candidates](../../../scripts/ledger-first/claim_links_fragments.py). The existing destination exclusions still apply. An uncertain character cannot fill a gap. Time and description statuses are logged only. Recognized report clocks were masked during [preprocessing](../../../scripts/ledger-first/reconstruct_luna.py). The [assignment code](../../../scripts/ledger-first/comparable_reports.py) uses at most three vehicles and anchors available at each cutoff. [Origin keys](../temporal-agreement/routes-key.csv) exclude two relays from scoring. One fictional scenario gives no population error bound.

## Offline replay

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 and Lean 4.23.0. Set SCRATCH_ROOT to the previous private evidence cache. The [wrapper](../../../scripts/ledger-first/replay-qualifier-scope.sh) disables inference. It reuses the unchanged [vehicle control](../temporal-bindings/results/vehicles.csv).

```bash
bash scripts/ledger-first/replay-qualifier-scope.sh "$(mktemp -d)/study"
```

The recorded run rebuilt the previous pipeline separately, then supplied that verified directory as the optional second argument. Its linker warned about duplicate -lobjc. The prior replay also matched with the new extension hooks. Nine unit tests passed. A fresh replay matched the frozen tables and scores. A second replay included the exploratory audit and matched all tables byte for byte.
