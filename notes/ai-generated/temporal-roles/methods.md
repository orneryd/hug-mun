# AI-generated methods · Event roles and constraints

Codex · 18 December 2026 · Exploratory study on exposed data · Independent review pending

[Report](README.md) · [First plan](protocol.md) ba3921b · [Exploratory recovery](followup.md) 514091e · Local sources checked 18 December 2026. Reused the [BEAM releases, source links, hashes, attribution and CC BY-SA 4.0 terms](../beam-full/methods.md), [corrected-v1](../temporal-coverage/README.md), [earlier packet and scoring contract](../temporal-hints/methods.md) and [calendar audit](../temporal-agreement/methods.md). Derived benchmark records retain those terms. No changes to upstream data.

## What was measured

[Masked contexts](../../../scripts/ledger-first/attach_infer.py) · [Prompt](../../../scripts/ledger-first/role_extract.py) · [Evidence predicates](../../../scripts/ledger-first/role_rules.py) · [Meter](usage.json)

One date per request from the prior retrieval union, up to 64 tokens each side. The date under examination is TARGET. Other date mentions are OTHER. No question, source IDs, rubric or key enters the request. The model returns up to two role proposals with positions for the underlying activity, action, evidence cue and connecting word. Zero permits abstention. Only words with letters can be pointed to. See [saved positions](predictions/fields.csv) and [per-slot outcomes](relations.csv). The latter omits unused slots.

GPT-6 Luna via Responses, default tier, reasoning none, no storage, seed or sampling overrides. Limits of 144 output tokens for relationships and 40 for selection. Twenty independent requests could be in flight, one example per call. Identical payloads reused within stage. All 2,584 distinct extraction and 429 selection calls were valid. Estimated USD 0.50418975 at [repository meter rates](../../../scripts/beam-full/api.py), under USD 2. No paid judge. The model, stimuli and lexical checks are correlated. This is a single run.

The interface preserves [the existing selector](../../../scripts/ledger-first/hint_panel.py). In all files plain means passages only, prior means new raw proposals, constrained means new checked proposals. In this study prior is a column name inherited from the harness. The latter two share the same extraction. Codes O, P, D, N and U mean action reported on the day, schedule, deadline, denial or replacement, and no exact attribution. An occurred-by bound has its own hint but counts as U for exact-day evaluation. A reported decision is an occurrence of deciding. It cannot by itself establish that the proposed act happened.

[Old cases](../temporal-attachments/controls.json), [extra cases](extra.json) and [spot key](../temporal-attachments/spot-key.csv) are AI-authored. Status checks compare sets, so two roles can be correct for one target. False occurrence counts require a nonzero action for an observed role on a target lacking any observed role. This broad metric misses confusion between two observed actions. For example the new two-date reporting case got both O labels but pointed twice to finishing. [Word choices](examples.csv) show the error. All actual selected fields remain leads.

## Storage and proof boundaries

[Projection](../../../scripts/ledger-first/role_panel.py) · [Graph writes, queries and history](../../../scripts/ledger-first/role_epochs.py) · [Lean model](../../../evidence/identity/TimeRole.lean) · [Axiom inventory](time-role.txt)

A fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) stored activities keyed by conversation, turn and absolute event token after date masking. A TimeClaim node linked by HAS_TIME carries the role, asserted calendar value, word positions, origin and validity interval. Role codes 1–7 denote occurred, completed, decision, scheduled, deadline, denied and by-bound. A missing year stays missing. The turn index plus one is a logical validity tick for the source claim. It is distinct from the stated date and database recording time. Origin is the mention ID, never an assertion of witness independence. Different sources can conflict. Cross-turn identity requires separate evidence.

```cypher
CREATE CONSTRAINT time_track FOR (v:TimeClaim)
REQUIRE temporal.epoch(v.since,v.until) GROUP BY v.event,v.role,v.origin
```

```cypher
MATCH (e:Activity {anchor:$event})-[:HAS_TIME]->(v:TimeClaim)
WHERE v.role=2 AND v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN v.day AS day
```

The [fixture](history.csv) checks the query, overlap rejection, a half-open change and db.temporal.asOf on a prior database snapshot. Python reduces returned distinct completion days to missing, unique or disputed. The BEAM run read back every projected relationship and passed the resulting hints through the indexed mention lookup. It did not invent corrections or use retrospective asOf reads on BEAM. No database changes.

Ten theorems constrain promotion, distinguish deadline from completion, and describe coexistence and exclusivity of claims given the key and intervals. Compared Python with executable Lean on all 5,186 candidate slots and 144 combinations of kind and flags. Rechecked 483 actual request renderings and 1,200 endpoint decisions with the previous Lean policies. These checks assume correct lexical flags, role meanings and anchor identities. They cannot certify model semantics or prove the DB implementation. In particular the local tests use a limited vocabulary, distances and punctuation. They can reject coordinated actions and accept a verb from the wrong clause.

## Scoring and replay

[Selection pointers](predictions/picks.csv) · [Scorer](../../../scripts/ledger-first/role_score.py) · [Post-score availability](../../../scripts/ledger-first/role_ceiling.py) · [Recovery](../../../scripts/ledger-first/role_clauses.py)

Checked the [private input hashes](manifest.csv), candidate IDs, order and exact plain payload hashes against b67250f. All [inputs](budget.csv) fit. Fresh baseline inference can vary. Count the first hybrid turn on abstention only for first-source scores. The primary pair metric needs two distinct explicit selections with cited source turns and matching month and day, allowing a missing year on either side but rejecting conflicting years. [Coverage](availability.csv) tests that distinct matching candidates exist independently of actual selections. It does not require their hints to be correct. Paired percentile intervals resample conversations 10,000 times, seed 20261218. The [duration check](duration-positions.csv) uses the absolute elapsed days between full selected dates and the first simple day/week criterion. [Separate denominators](durations.csv) vary by method. The common comparison excludes every case missing a calculation in any arm. No condition checks overall answer quality.

The [exploratory comparison](recovery.csv) counts repeated cue groups by source-local event token, role and cue position across distinct date mentions. It accepts a following deadline or cutoff only with a shared proposed event, an accepted earlier completion in text order, an allowed comparator and no accepted role on the second date. Compared the completion records before and after in two fresh databases. This repair was developed on the exposed February example and did not alter the primary result.

Apple silicon macOS, Python 3.12.16, Go 1.27.4 within the evidence module, Lean 4.23.0 and Ruff 0.17.7. With the [prior private prerequisites](../temporal-hints/methods.md) and temporal-hints-v1 available, run the [offline replay](../../../scripts/ledger-first/replay-time-role.sh). It rebuilds indexes and compares tables to frozen outputs. It cannot reproduce the hosted service or billing. The linker warned of a duplicate Objective-C library. The previous study replay also matched after sharing the existing packet builder.

```bash
bash scripts/ledger-first/replay-time-role.sh "$(mktemp -d)/study"
```
