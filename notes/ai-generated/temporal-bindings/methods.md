# AI-generated methods · Participant and temporal field matching

Codex · 19 December 2026 · Offline replay and exploratory analysis · Independent review pending

[Results](README.md) · [Protocol](protocol.md) f5c3afb · [Primary freeze](results/frozen.csv) 4f21b65 · [Ranking freeze](extension/frozen.csv) 9a194f2 · [Contraction freeze](contractions/frozen.csv) 7ebf77d. All code references below identify orneryd/hug-mun 1301fde unless stated otherwise.

## Inputs and access

Local sources checked 19 December 2026 at e1b5268. See [BEAM and BEAM-10M data, versions, licenses and hashes](../beam-full/methods.md), [three corrections](../temporal-coverage/README.md), [parallel retrieval](../temporal-parallel/methods.md), [fictional routes](../temporal-agreement/methods.md) and [specialist clocks](../temporal-specialists/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No real incident data. The replay reconstructs the overlay, checks 1,997 unchanged probes and keeps every question unchanged.

Reuse frozen gpt-6-luna [literal question pointers](../temporal-actions/methods.md) and [masked source pointers](../temporal-reconstruction/methods.md), including those protocols' decoding settings, prompts, hashes and limitations. No fresh inference, embedding, paid calls or grading. The [trial](../../../scripts/ledger-first/binding_trial.py) checks the parallel context hashes and character totals. No extra turns or model context. Original passages remain private. Extraction operates on dated windows in the union of selected passages. It does not index the entire conversations.

## Field and selection rules

Ingest 1,977 masked BEAM windows. Reuse the earlier trailing clause split. Keep 1,740 proposed slots with an action and time ownership for observation, plan or deadline. A slot ID is twice the one-based input number plus the zero-based slot position. The [matching rules](../../../scripts/ledger-first/binding_rules.py) check participant, role, action, object, temporal relationship and any requested ordinal in one slot. Normalize first-person singular and plural separately. Unresolved pronouns lack IDs. Roles use action and voice heuristics with a generic agent default. The object comparison tests a proposed head against eligible words in the question span. It cannot establish full object identity or exclude every unrelated noun. Participant IDs are scoped lexical values. The earlier checked comparator also used a different question splitter and retained its older index, so only the new pooled and filtered variants isolate the gate.

In a fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod), create a node key, per-slot temporal epoch constraint and scope/action index. Store typed fields and reporting turn. Query only the scope and allowed turns through the maximum visible turn. Check every returned ID and field against the offline inventory before ranking. A second fresh graph [materializes ordered days](../../../scripts/ledger-first/parallel_trial.py) for eligible claims with complete dates and verifies every PRECEDES link. The temporal epoch is per record. It does not enforce exclusivity across events. Matching and path following run in Python. No index speed or database engine claim.

For both question endpoints in textual order use Luna's literal span, actor, action, role and ordinal. Among 400 sides, 362 supplied a usable span and action. Score shared normalized terms once, two points for seven or more characters and one otherwise. Reject empty overlaps and a lone action stem. Abstain on tied top scores. Strict requires all field comparisons. One-field variants skip only the named comparison. Compatible permits missing participant, role or time values while rejecting explicit mismatches. All use the same final gate. The exploratory tie and bonus variants use the count of matches, ignoring unrequested ordinals.

The [pointer audit](../../../scripts/ledger-first/binding_score.py) uses expected sources only after freezing. Count endpoints with any compatible day in the appropriate source and lexical pool. For each field prioritize a match, then two differing known values, then missing source, query or both. Select the lowest qualifying slot per missing source example. The replay reports how many tokens are first-person contractions. [Before](extension/actor_audit.csv) and [after](contractions/actor_audit.csv) samples have different membership. The contraction variant recognizes straight and curly apostrophes in first-person forms and restricts contracted-source promotion to “I've” and “we've” with existing checks. Lowercase forms may still fail the earlier subject check. This also reduced visible complete day nodes from 31 to 28 and links from four to three.

## Decisions and limitations

The [Lean model](../../../evidence/identity/Bindings.lean) proves eight statements about field agreement, unique candidate and owner requirements, incomplete dates, exclusion of scheduled and deadline dates, distinct slots within scope, supplied path evidence and positive day subtraction. [Axiom audit](bindings.txt). Lean assumes faithful input flags, counts, identities and graph reachability. It does not prove the parser, NornicDB or natural-language truth. Python and Lean compare all strict field decisions and every selected pair's elapsed result. Each run has 3,718 comparisons including fictional activity checks. Primary, ranking and contraction runs evaluate 54, 239 and 228 pairs respectively across methods. Repeated pairs are possible. [Synthetic tests](../../../scripts/ledger-first/test_bindings.py) supply pointers by hand and include a positive seven-day path. The special booking rule covers a narrow explicit date-first clause.

The [scorer](../../../scripts/ledger-first/binding_score.py) checks private and public prediction hashes before loading labels. It preserves ordered source groups even when their order differs from question order. Date compatibility allows an unspecified year, while elapsed arithmetic requires explicit complete days, two unique eligible slots and a forward path. Same-day, reversed and partial intervals abstain. A wrong-source count includes opposite-end selections. For uncertainty use the [paired conversation bootstrap](../../../scripts/ledger-first/competing_audit.py), 10,000 draws, seed 20261218. Wins and losses count questions. Intervals measure percentage-point changes across mapped endpoints or paired questions. No multiple-comparison adjustment or independent holdout.

For each fictional report reuse the frozen [parallel vehicle pools](../temporal-parallel/results/vehicles.csv) of at most three vehicles per cut. Recompute the optional or required activity gate from each report's own pointers and clock. Exclude two relay origins after selection. A first-person sighting requires a vehicle object. A movement requires an explicit vehicle subject, motion verb and following object. This is an activity filter on replayed route choices. No new vehicle resolution or independent activity gold labels. The 18 related reports form a single scenario.

## Reproduce

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Lean 4.23.0 and Go 1.27.4. With the prior private snapshots under SCRATCH_ROOT and the earlier environment on PATH, run the [offline script](../../../scripts/ledger-first/replay-bindings.sh) in a new directory.

```bash
bash scripts/ledger-first/replay-bindings.sh "$(mktemp -d)/study"
```

The script rebuilds the probe and previous study, runs the theorem checks and unit tests and compares all three sets of predictions and scores byte for byte. Identical tables are stored once. The linker warns about duplicate -lobjc. This is a development replay. It does not measure release performance.
