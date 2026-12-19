# AI-generated methods · Participant roles and conflicting schedules

Codex · 19 December 2026 · Exposed cases · Independent review pending

[Report](README.md) · [Protocol](protocol.md) 51479cc · [Primary rules](../../../scripts/ledger-first/participant_roles.py) e6bcf91 · [Grammar sensitivity](sensitivity.md) 2cf81b5 · [Revision diagnostic](trace-plan.md) 7c8b338

## Inputs and separation

Local sources inspected 19 December 2026. Rebuilt Hug-Mun 43bfe9c [event study](../temporal-event-evidence/methods.md) including the accent and qualifier checks. Reused [BEAM and BEAM-10M versions, hashes and licensing](../beam-full/methods.md), [corrected-v1 changes](../temporal-coverage/README.md), [saved Luna passes and settings](../temporal-specialists/methods.md), [qualified request parser](../temporal-query-intent/methods.md) and [fictional reports and route checks](../temporal-agreement/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No fresh inference, grading charges or real police records.

Replay all 2,533 indexed mentions with at most 29 local tokens inside the prior 129-token allowance. Keep 2,628 appearances per search arm, prior 16,000-character selector cap, three candidate orders and nominations. Compare 600 baseline rows to the prior combined policy before evaluating. The [trial](../../../scripts/ledger-first/participant_trial.py) freezes [predictions](results/frozen.csv) before the [scorer](../../../scripts/ledger-first/participant_score.py) reads mappings or rubrics. Five unmapped cases stay in the 200-question panel. Original and corrected-v1 have 121 numeric day/week targets, or 153 with expanded wording. Cases are correlated. A single changed question cannot establish a general improvement.

## What the rules mean

[Graph writer](../../../scripts/ledger-first/participant_graph.py) · [Role trace](results/participants.csv) · [Question trace](results/requests.csv)

In a fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) instance each participant link belongs to an evidence record. Evidence points to a provisional episode. Participant IDs are scoped mention keys. In particular, a first-person token is a speaker hypothesis. It does not verify speaker continuity. The database readback checks all role edges at zero and the last recording turn. These cuts exercise visibility, with no claim of a historical correction test.

```cypher
MATCH (p:Participant)-[r:IN_ROLE]->(e:Evidence)
WHERE e.since <= $tick AND (e.until IS NULL OR $tick < e.until)
RETURN e.uid,p.pid,r.kind,r.mode
```

Of 384 accepted date claims, 40 received 42 role edges. These include 21 associations, eight scheduling references, five asserted and six intended attendance references, and two intended hosts. There were no explicit organizer or reporter edges in the accepted BEAM subset. Mode 1 records an assertion and mode 2 an intention. Reported speech is a claim, with no guarantee of independent observation. A requested actual role requires an asserted matching subject and role. The gate can only narrow existing eligible evidence. Questions with no single recognized requirement keep the earlier behavior. Only four of the 20 initial role requests reached a nonempty eligible pool. The [stricter parser](../../../scripts/ledger-first/participant_sensitivity.py) kept 16 requests, the same four nonempty. [Its manifest](explicit/frozen.csv) references the primary files when byte-identical.

Temporal comparison requires one explicit scoped alphanumeric identifier per claim in the same namespace (booking, reservation, ticket or event). Distinct identifiers represent separate bookings in this model. Shared identifiers with different temporal roles or incomplete dates stay unresolved. Same-role full dates can agree or conflict. Only an explicit replacement cue in a later report about the same schedule can classify a reschedule. The query discards the earlier schedule only for a current-date request. This is a pairwise policy, with no full revision-chain solver or guarantee that people use identifiers consistently.

[Post-score trace](../../../scripts/ledger-first/participant_trace.py) · [Cue audit](explicit/cue_counts.csv)

The broad screen includes unrelated moves and changes. The narrower pattern identified seven reschedule or postponement cues among the original spans. Of these, three had a candidate appearance for a schedule request. Only one also passed the preliminary source and text checks. The trace assumes schedule typing for this check only. It bypasses downstream uniqueness and does not update stored data. The named venue or counterpart comparison links possible descriptions only. Its two matches supply no independent proof of identity.

For dispatch, the reporter is local to each report. Keep earlier grounded relay roots and separate reporter-only, explicit first-person witness and relay cues. A witness-specific answer requires both an observation cue and a checked vehicle. The [authored key](../temporal-agreement/routes-key.csv) scores origins and vehicles only. It supplies no general witness-role ground truth.

## Proof and replay

[Nine theorems](../../../evidence/identity/Participant.lean) · [Axioms](participant.txt) · [Synthetic cases](../../../scripts/ledger-first/test_participant_roles.py) · [Runner](../../../scripts/ledger-first/replay-participants.sh)

Lean requires the requested actor and role to match and forbids intention as proof of an actual role. It checks replacement prerequisites, no implicit replacement, distinct keys, missing keys, incomplete dates and conflicts. The executable matched Python on 648 synthetic edge combinations, 12 authored relationship pairs, all 1,173 scoped BEAM pairs and the role decisions supplied by the benchmark and report checks. These properties assume correct labels and well-formed calendar inputs. They do not verify English, identity extraction, database semantics or the truth of an account.

On Apple silicon macOS with Python 3.12.16, Lean 4.23.0, Go 1.27.4 in the evidence module and Ruff 0.17.7, run from the repository root with the prior private snapshots. The linker warned about a duplicate Objective-C library. The final comparison reused the event directory rebuilt in this session via the optional second argument and matched all recorded CSVs.

```bash
bash scripts/ledger-first/replay-participants.sh "$(mktemp -d)/study"
```
