# AI-generated methods · Authority of search results

Codex · 18 December 2026 · Exposed development data · Independent review pending

[Results](README.md) · [Protocol](protocol.md) 262599c · Hug-Mun baseline 1f54893. Sources inspected locally 18 December 2026. Reuse the [three-pass inputs, model settings and prior results](../temporal-specialists/methods.md), [BEAM and BEAM-10M source versions, splits, licenses and hashes](../beam-full/methods.md), [three-entry sensitivity overlay](../temporal-coverage/README.md) and [fictional reports and route definitions](../temporal-agreement/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No real reports. No original files changed.

## What the proof covers

[Lean policy](../../../evidence/identity/AnswerGate.lean) · [Axiom report](answer-gate.txt) · [Executable implementation](../../../scripts/ledger-first/answer_gate.py)

An untrusted lead is an integer locator. For fixed offered evidence and a fixed query, the eligible set is independent of this locator. The only admissible answer is a unique eligible record matching the lead. Changing the lead can suppress an answer, but two successful leads cannot produce different records. Eligibility requires a positive ID, matching nonempty scope and role, and positive grounding, matching and checking flags. Ambiguity blocks promotion. A deadline cannot answer a request for an occurrence under these role codes.

Elapsed time requires two selected, distinct record IDs in the same scope with positive date ordinals and eligible temporal roles. The result is the absolute difference in days. Lean checks the endpoint obligations and symmetry. An output of zero in the executable encoding denotes absence. A legitimate zero-day result is encoded as one.

The proof assumes the evidence flags, role coding, source universe, ordinals and IDs are correct. It does not establish the meaning of a sentence, actor identity, the completeness of the retrieval pool or truth of a report. In particular, a search engine that changes the offered pool can change the answer. Three reads by the same model do not create independent witnesses.

## Frozen retrieval and answer paths

[Passage policy](../../../scripts/ledger-first/answer_passages.py) · [Trial](../../../scripts/ledger-first/answer_trial.py) · [Decisions](results/decisions.csv)

Rebuild the previous ingestion and selection paths offline from GPT-6 Luna request hashes and schema choices. Preserve all 200 question rows, 2,628 candidate appearances per arm, masked windows of up to 129 tokens, 29-token selection passages, the same 16,000-character maximum and original output caps. No added generation or context. Prior uses provisional hints, constrained uses checked hints, plain uses passages. Reuse exactly the same selected IDs for both verification methods and both scoring views.

For each [question fragment](../../../scripts/ledger-first/endpoint_refs.py), classify the requested time as deadline, decision, plan, completion or other occurrence, in that priority order. Require the same scope and exact source date span inside a visible report. Use [stemmed terms and identifier checks](../../../scripts/ledger-first/independent_gate.py) with at least one shared term, half of the wanted terms and containment of numeric tokens. This is a coarse match. For example, the question about setting a deadline in case 1M-02-1 was routed to the due date role. A matching source and day do not validate that interpretation.

Stored uses the earlier roles read from NornicDB. Explicit also allows a small deterministic grammar for direct dates, recognized past verbs and explicit schedules or deadlines. Both require a local clause without rejected uncertainty, negation, a question mark or a competing date. The short window can truncate a sentence. Reported roles that conflict under the policy are withheld. Completion can satisfy a generic occurrence. Partial dates remain incomplete. Each path [writes and reads back](../../../scripts/ledger-first/role_epochs.py) scoped mention roles using a fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) activity key, role index and temporal epoch constraint. Answer selection and day subtraction run in Python and executable Lean. The test does not measure engine speed or prove a database change is needed.

[Scoring](../../../scripts/ledger-first/answer_score.py) runs after [freezing both prediction files](results/frozen.csv). Earlier replay scores never enter the verifier. A pair requires both mapped source turns and compatible month and day, with years matching if both present. Five unmapped questions stay in the coverage counts. The absolute day difference diagnostic uses the original [day/week parser](../../../scripts/ledger-first/hint_duration.py). The corrected view changes the rubric only. Calendar entries with an absent label receive no correctness score. With zero complete answers, precision and a comparative accuracy interval are undefined.

[Exploratory audit](../../../scripts/ledger-first/answer_audit.py) partitions failures and checks numerical coincidences after scoring. In [46 synthetic mentions](results/controls.csv) the stored and expanded filters retained five and seven of 21 occurrences, respectively, with no false occurrences among 25 others. These are occurrence checks before question matching. The artificial leap-day integration test separately demonstrates a successful two-day answer and refusal after a competing fact appears.

## Fictional dispatch

[Report checks](../../../scripts/ledger-first/answer_dispatch.py) · [Per-report decisions](results/routes.csv)

Use the same 20 reports, three-pass field outputs and reference sightings. Keep the original route result as the lead. An ambiguous lead supplies no unique ID. Recheck receipt, cited minute, a unique literal place or alias and supported plate positions. An uncertainty marker can suppress an entire tag. This conservative rule may suppress correct characters. Recompute [travel feasibility](../../../scripts/ledger-first/agreement_routes.py) across all tracks with the original one-minute tolerance and receipt cutoff. Require unique agreement with the lead. An empty feasible set counts as conflict. A missing time or place counts as unknown. Disagreement with a sole feasible track is reported separately.

The attribution sensitivity view requires a self-source claim after the earlier citation audit. Unsupported origins remain unresolved. The two authored relays are removed only in scoring, leaving 18 reports about three correlated tracks. One changed report is material on this small designed panel. These conditional compatibility results cannot establish vehicle identity or field performance.

## Reproduction

[Offline runner](../../../scripts/ledger-first/replay-answer-gate.sh) · [Tests](../../../scripts/ledger-first/test_answer_gate.py). Apple silicon macOS, Python 3.12.16, Lean 4.23.0, Go 1.27.4 and Ruff 0.17.7. With the previous private snapshots and toolchain on PATH, run from the repository root.

```bash
bash scripts/ledger-first/replay-answer-gate.sh "$(mktemp -d)/study"
```

The runner rechecks the earlier 31 tests and 6,870 saved extraction outputs, including abstentions, then five new tests. Python and executable Lean agreed on 1,200 BEAM trials, 40 route trials and 288 combinations of evidence flags, identifiers, scope, cardinality and roles, plus endpoint and integration examples. All recorded tables replayed. The linker warned about a duplicate Objective-C library. New API spend was USD 0.
