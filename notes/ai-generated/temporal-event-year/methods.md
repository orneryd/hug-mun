# AI-generated methods · Evidence for missing years and conditional clocks

Codex · 19 December 2026 · Local replay · Independent review pending

[Plan](plan.md) 4c15f15 · [Year and clock seal](seal.csv) 9e28982 · [Selection plan](selection-plan.md) 0b5ae9f · [Pair seal](pairs/pair-seal.csv) 16b949a. The selection study followed inspection of the year results. The loss breakdown is descriptive. No held-out split, official grade, new inference or paid calls.

## Fixed inputs

Use [orneryd/hug-mun dfc015f](https://github.com/orneryd/hug-mun/tree/dfc015fc9b0f884b037aaf49a2f293b864d44105/notes/ai-generated/temporal-event-requery) and its [methods and toolchain](../temporal-event-requery/methods.md), [BEAM snapshot and license](../beam-full/methods.md), [embedding inventory](../temporal-attention-window/results/inventory.csv), [reader settings](../temporal-assertion-choice/methods.md), [report graph](../temporal-event-spans/methods.md) and [fictional fixture](../temporal-agreement/routes-plan.md).

We rebuilt 100 conversation graphs and one synthetic graph on the pinned NornicDB integration, then replayed both prior studies. Use the existing two 16,000-character views independently, with at most 192 reports per view. Original Qwen3.5 9B request hashes, abstentions and choices remain frozen. Each of 200 temporal questions contributes two endpoints for each view and selector. All 800 previous pair decisions are checked against the baseline. Original and corrected v1 share predictions. Only numeric labels supported by the previous parsers count toward the 150 expanded and 121 narrow results. The paired change in right answers uses 10,000 conversation resamples with seed 20261218. Comparisons are exploratory and correlated.

## Eligibility and time

[inspect](../../../scripts/ledger-first/event_year.py) handles missing years on single dates. Compare another turn with one explicit date, the same role and the same case-folded text after replacing the date and normalizing whitespace and terminal punctuation. Require two distinct terms after date removal. Preserve the statement offsets. The graph stores date triples, so re-read the original date in the assertion and require triple agreement before forming a key. The first run incorrectly expected date offsets in the graph. A failing projection test captured the mismatch before the corrected freeze.

Conflicting years, month/day disagreements or flagged matching witnesses block promotion. Repeat language, a caution flag or mismatched target role can also block a partial date. Explicit dates retain the earlier eligibility rules. The procedure checks wording, not independence or real-world identity. Support requires a different turn, which can still be a copy. Distinct wording can hide a contradiction.

[Calendar projections](../../../scripts/ledger-first/event_year_trial.py) separate candidate pairs and calendar shapes in an ephemeral NornicDB database. A known year on one side fixes the conditional calendar. With neither year, 2000 and 2001 represent leap and ordinary years. Exclude impossible dates. With both years present, use the original dates even across years. Use a fresh scope for each hypothesis, a node key, nonoverlapping day epochs, DATED links and PRECEDES steps. Check returned day links and walk them in Python, verifying absolute distance against direct subtraction. The original assertions never receive a hypothetical year. A pair must use distinct assertions. The conditional column includes already verified answers.

[Pair search](../../../scripts/ledger-first/event_year_pairs.py) filters the same lists and ranks pairs by summed rank, worst rank and then individual ranks. Ignore impossible or calendar-dependent distances. For unanimity require one distinct duration over all eligible pairs. The [offline audit](../../../scripts/ledger-first/event_year_audit.py) uses source labels only after sealing. It scans other reports with one complete date for the full-graph diagnostic. That diagnostic exceeds the reader budget and cannot change its choices. The role and caution counts are separate filters after requiring one date.

[Clock controls](../../../scripts/ledger-first/event_year_score.py) use the [fixture reference](../temporal-agreement/map.json) and receipt offset, with explicit meridiem interpreted on dispatch day. The bounded arm admits exactly one matching clock instant at most 12 hours old, excluding the lower boundary. Relative times subtract from receipt. Approximate readings and relays cannot select a minute. Scores use truth_minute, not the transcribed estimate. Reuse sealed vehicle and movement choices at each cutoff. No real incident records.

## Proof scope and replay

[Eight Lean theorems](../../../evidence/identity/EventYear.lean) require nonempty, unblocked, unanimous evidence for an accepted value. Conflicting evidence precludes acceptance. Adding a matching value preserves agreement. The strict projection abstains on conditional inputs. [Executable checks](../../../evidence/identity/EventYearMain.lean) compare 1,600 year decisions and 1,600 duration decisions with the Python run. These proofs assume the candidate values and flags. They do not establish extraction accuracy, calendar completeness, clock bounds, selection correctness or equivalence of the full pipeline. The pair follow-up uses the same Python rule with separate graph checks.

Use the [prior replay instructions](../temporal-event-requery/methods.md) with absolute paths, private inputs and Lean 4.23.0. REPLAY is the completed recursive workspace and YEAR is a fresh private directory.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-event-year.sh "$REPLAY" "$YEAR"
```

The [script](../../../scripts/ledger-first/replay-event-year.sh) checks both seals and compares all committed CSVs. The initial run used the historical exports. The clean run used rebuilt graphs with the same frozen model decisions.
