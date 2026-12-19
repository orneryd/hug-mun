# AI-generated methods · Second retrieval under a fixed context budget

Codex · 19 December 2026 · Development experiment · Independent review pending

[Results](README.md) · [Protocol](protocol.md) e85ab2e · [Primary predictions](results/frozen.csv) 6c50cfd · [Diagnostic plan](retention.md) e52cfaa · [Protected predictions](protected/frozen.csv) a69230b · Code references identify orneryd/hug-mun 4f7ba35. Local inputs checked 19 December 2026.

## Inputs

Start at [the qualified-date study](../temporal-qualified/methods.md) e73eefe. Reuse the [BEAM and BEAM-10M versions and licenses](../beam-full/methods.md), [three-edit sensitivity overlay](../temporal-coverage/README.md), [first-pass hybrid and lexical rankings](../temporal-parallel/methods.md), [Luna question spans](../temporal-actions/methods.md), [date windows](../temporal-reconstruction/methods.md) and [fixed slots](../temporal-stages/results/plain.csv). Derived BEAM annotations retain CC BY-SA 4.0. Cached readings retain the earlier prompt and decoding settings. No model, judge or paid calls. No held-out evaluation.

The [inventory](results/inventory.csv) identifies 100 conversation inputs by checksum. Use the first 1,000 characters per user turn after the [prior cleaning](../../../scripts/ledger-first/parallel_search.py). The resulting 163,559 excerpts contain 15,978 recognized date windows. The search can see the completed user conversation, including statements after an event. It cannot see another conversation, scoring groups, answer keys or rubrics. Index coverage excludes assistant text, truncated tails and dates the parser misses.

## Passage selection

The [trial](../../../scripts/ledger-first/requery_trial.py) verifies the first context hashes and reproduces prior readiness and answers. The prior choice supplies a seed for each unresolved endpoint with usable question terms. If no date slot exists, use the first-pass turn with the highest sum of inverse document frequencies for matching terms. In total 352 of 400 endpoints had seeds. This is a provisional identity represented by a passage, not an entity identifier.

The [search](../../../scripts/ledger-first/requery.py) indexes each conversation once. It examines 16 words before and eight after each masked day. Each term has weight log((turns + 1) / (turns containing the term + 0.5)). Both second-pass rankings use the earlier structured endpoint span with its actor and proposed references. The event variant adds up to six rare terms from the seed window or fallback turn. It also uses the seed day. This jointly tests terms and day priority. It cannot attribute effects to either alone.

Require a question term or two added terms. Require two distinct matches overall except for a single-term question or a matching seed day. Rank an eligible year witness first, then a same-day full date, then weighted term overlap with added terms scaled by 0.8 and a one-point bonus for an explicit year. Question-only omits added terms and day preferences. Keep the best window per turn. Ties favor earlier turns and lower window numbers.

Alternate candidates from each endpoint. Protect the first eight turns, seeds and selected source turns. Remove the lowest ranked unlocked turns until the candidate fits. Roll back unsuccessful swaps. Keep at most two additions per endpoint. The exploratory run also locks every previously retrieved turn containing a recognized day. The same parser supplies day mentions for scoring, so protecting them mechanically prevents losses on that metric. [Primary contexts](results/retrieval.csv) · [Protected contexts](protected/retrieval.csv)

The budget covers the final evidence including turn headers. Each question uses at most its initial characters and turn count, bounded by 16,000 and 24 respectively. The index and second retrieval cost extra computation. The study does not measure speed or total search work.

## Verification and scoring

Rebuild visible [typed constraints](../../../scripts/ledger-first/fact_times_trial.py) and apply the [prior year and schedule gate](../../../scripts/ledger-first/qualified_trial.py) at the latest retained turn. Preserve the prior selected slots in all arms. Newly retrieved windows can supply evidence without getting fresh model annotations. [NornicDB a9ac4314e082](../../../evidence/go.mod) checks typed gaps in fresh isolated databases with [temporal epochs and revision edges](../../../scripts/ledger-first/fact_times_graph.py). Passage ranking runs in Python. This experiment cannot diagnose database ranking performance.

The [six new Lean theorems](../../../evidence/identity/Requery.lean) check the declared context limits, preservation of protected turn IDs, unique final turns and admission counts, provenance of additions, witness restrictions and assignment from a singleton subset. [Axiom inventory](requery.txt). Costs, shared terms, scope, uniqueness and feasibility enter as data. The [scorer](../../../scripts/ledger-first/requery_score.py) separately recomputes actual context lengths and hashes. The proofs do not establish that a lead concerns the right event or that a witness is factually independent. [Synthetic counterexamples](../../../scripts/ledger-first/test_requery.py) include unrelated leads, self-links, relays, unavailable evidence, conflicting times and excess context.

Per run, Lean agreed with Python on 600 contexts, 611 report gates, 80 vehicle decisions, 726 date checks and 600 interval requests. NornicDB results matched the interval evaluator. Both analyses freeze predictions before scoring. Earlier exposed results informed the design. Source and date presence use [hit](../../../scripts/ledger-first/parallel_score.py) on 195 mapped questions. A matching day may describe a different action in the same passage. The [paired bootstrap](../../../scripts/ledger-first/competing_audit.py) samples conversations with replacement 10,000 times using seed 20261218. The 95% limits are descriptive percentile intervals. Both rubric versions share predictions. The [strict](../../../scripts/ledger-first/hint_duration.py) and [expanded](../../../scripts/ledger-first/qualified_follow.py) parsers inspect the first rubric item. Neither measures open-ended answer quality.

## Fictional sightings

Keep the [fictional map and inputs](../temporal-agreement/methods.md), [checked clocks](../temporal-specialists/methods.md) and [checked plate fragments](../temporal-actions/results/routes.csv). Only received reports are available at each cut. The [second lookup](../../../scripts/ledger-first/requery_reports.py) uses at most the original three vehicle candidates. A different report can constrain a track if it is not marked as a relay, has at least two checked symbols identifying a single vehicle and meets the prior anchor travel constraints. Require one feasible target minute within the prior one-minute tolerance that is compatible with some feasible minute for each linked sighting. This is a local consistency test. It does not solve joint routing for every witness. No recursive endorsements. The reference key excludes two relays only during scoring. These synthetic results have no field validation.

## Reproduction

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Go 1.27.4 for the embedded probe and Lean 4.23.0. The prior build reported a duplicate -lobjc linker warning. With the pinned private cache under SCRATCH_ROOT and these tools on PATH, run the [offline wrapper](../../../scripts/ledger-first/replay-requery.sh).

```bash
bash scripts/ledger-first/replay-requery.sh "$(mktemp -d)/study"
```

The validation run rebuilt the prior study separately and supplied its directory as the optional second argument. The repeat matched primary and protected tables byte for byte. Identical protected files are stored once in the primary folder. The shared [vehicle control](../temporal-bindings/results/vehicles.csv) retains its earlier location.
