# AI-generated methods · Scope of temporal evidence

Codex · 19 December 2026 · Local offline replay · Independent review pending

[Initial plan](plan.md) b55a49a · [First seal](seal.csv) bcf0a8a · [Follow-up plan](mention-plan.md) dd6d681 · [Mention seal](mentions/seal.csv) 170e2a8. Aggregate cue counts were inspected before planning. Conversations and fixtures have been used in earlier studies. No held-out result, new model calls, paid judge or product change.

## Inputs

[orneryd/hug-mun 06464be](https://github.com/orneryd/hug-mun/tree/06464befdcd1515b96293f35de68bb5e54014745/notes/ai-generated/temporal-event-year) defines the prior year rules and [replay environment](../temporal-event-year/methods.md). See [BEAM provenance and license](../beam-full/methods.md), [BGE-M3 input hashes](../temporal-attention-window/results/inventory.csv), [report graph](../temporal-event-spans/methods.md), [retrieval and model settings](../temporal-event-requery/methods.md) and [fictional reports](../temporal-agreement/routes-plan.md).

The first run used the frozen exports. The clean replay rebuilt the baseline report graphs from 163,559 user turns, both retrieval views and the earlier year study. Keep the date-preserving and recursive windows separate. Each contains at most 16,000 characters with source pointers and up to 192 candidate reports. Use the previous first-ranked and Qwen3.5 9B choices from at most six statements per endpoint. The reader never sees the new classification. This isolates downstream eligibility and arithmetic.

## Source projection

[Ingestion](../../../scripts/ledger-first/claim_scope_graph.py) reads the graph exports and corresponding original text before questions. Re-parse every statement with date triples. A mismatch with the stored dates would leave no local fields. There were zero mismatches. In each isolated NornicDB database, use a node key on Assertion and a HAS_DATE edge carrying role and caution to a DateMention with half-open source offsets. Verify every returned tuple. Link to the original text through conversation, turn and offsets. No extra text enters the reader.

[Classification](../../../scripts/ledger-first/claim_scope.py) uses local wording to identify an occurrence candidate, schedule, due date or bound. A recognized comparison or follow-up can end a clause. Retain inherited cautions, questions and broad correction or negation blocks. A regression test caught a trailing question mark detached by a comparison. The final rule checks that suffix. Lexical cues can miss implicit plans, double meanings, corrections in another turn or unclear identities. The caution-only comparison preserves bounds and therefore changes more than uncertainty alone.

[Selection](../../../scripts/ledger-first/claim_scope_trial.py) requires a unique clear mention matching the requested role, or abstains. Only the last arm permits multi-date statements. Retain previous missing-year and conflict checks. Compare calendar distances across 418 isolated graph scenarios. The [literal extension](../../../scripts/ledger-first/claim_scope_mentions.py) uses 563 additional scenarios, one date per statement and a separate table of source pointers and flags. The conditional column assumes a shared year only when one or both years are absent. Hypothetical years cannot become verified dates. The [graph walker](../../../scripts/ledger-first/event_year_trial.py) checks scoped day links against direct subtraction.

## Scoring and proof

[Scoring](../../../scripts/ledger-first/claim_scope_score.py) checks hashes before loading references. Score the same predictions on the original and corrected v1 numeric subsets of 150 and 121 questions. Verify the baseline for all 800 combinations of 200 questions, two views and two readers. Report the 195 source-mappable questions separately. A match requires different statements, the cited user turns and compatible dates. Missing years are compatible for this diagnostic. The source count precedes elapsed-time checks. The 95% intervals use 10,000 paired conversation resamples with seed 20261218. Counts of role differences, question cues and caution flags overlap. The first two use the parsed target and date roles and either an initial question cue or a question mark.

For fiction, retain the earlier vehicle and movement decisions and time assumptions. Compare the same broader caution vocabulary across whole reports and sentences containing a time. Keep relays excluded in the literal extension. Check transcribed and occurrence minutes separately. The single approximate discrepancy in r05 was known from prior fixture inspection.

[Seven Lean theorems](../../../evidence/identity/ClaimScope.lean) prove source membership, agreement with the requested role, absence of a flag and unique eligibility under the formal rule. In particular a due date, schedule or bound cannot supply an occurrence when correctly typed. The [executable](../../../evidence/identity/ClaimScopeMain.lean) checks 20,435 decisions across the five classification arms. This assumes correct inputs. It cannot certify language interpretation, event identity or the literal diagnostic.

## Replay

Use the previous [private input setup](../temporal-event-requery/methods.md) with Lean 4.23.0. REPLAY is the completed recursive workspace. SCOPE is a fresh absolute private output path. The [script](../../../scripts/ledger-first/replay-claim-scope.sh) checks both seals and compares the published tables.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-claim-scope.sh "$REPLAY" "$SCOPE"
```
