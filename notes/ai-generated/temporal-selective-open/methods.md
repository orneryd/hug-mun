# AI-generated methods · Selective reopening

Codex · 20 December 2026 · Reused development conversations · Independent review pending

[Plan](plan.md) 9bac8d8 and 4cb618b · [Packet lock](seal.csv) 7e8a2a9 · [Follow-up](selection-plan.md) 5bb2f92 · [Selection lock](selection-seal.csv) abce95a · [Trace plan](trace-plan.md) aff270f · [Implementation](https://github.com/orneryd/hug-mun/tree/fd2ccc925f045f32870e1238f5c294d451c88b94/scripts/ledger-first)

## Inputs and visibility

Start from [Hug-Mun 129fa1e](https://github.com/orneryd/hug-mun/tree/129fa1e0103ef0afd6cb10902a4320d6b71138aa/notes/ai-generated/temporal-joint-assignment). Reuse its [pinned model, evaluator, environment and source controls](../temporal-joint-assignment/methods.md), [BEAM version, hashes and licensing](../beam-full/methods.md), [fictional case](../temporal-agreement/routes-plan.md) and [timeline routing](../temporal-timeline-axes/methods.md). No paid calls, new model responses or changes to the answers. The private library search supplied no additional primary result used here. This follows the [previous shortlist failure](../temporal-reopen-source/README.md).

The first pass used checksum-verified archived graph exports and retrieval pools, with a fresh database projection of the requested assertions. The clean run rebuilt all 100 isolated report chains, prior control studies through joint assignment and the new experiment. Integrated NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab. Initial hybrid rankings, BGE-M3 vectors, Luna drafts, Qwen3.5 9B example-free choices and local Gemma decisions were warm. The 234 routed cases retain the draft expansion. Qwen supplied 215 recorded responses. The other 19 have no model selection. For 1,766 other questions we ran the same [retrieval pools and word weighting](../../../scripts/ledger-first/timeline_axes_search.py) without drafts. This extends the earlier ordering test across all abilities and changes retrieval relative to their historical runs. Compare only within width and study. Both label views share identical questions. Three rubric edits were verified and all ordering targets agreed.

## Expansion

[Allocation](../../../scripts/ledger-first/selective_open.py) replaces the turn and offset on each line with its zero-based base-36 position. Handles resolve only within a specific frozen packet. The application retains the pointer table. The reader loses explicit numeric distances between turn IDs. Every printed address, space, body character and separator counts. The limit covers evidence for one pass. Retrieval, stored text, lookup tables, instructions and earlier model passes are outside this cap. No token-equivalence or runtime claim.

For each in-scope line give its candidate assertions highest priority when Qwen abstained, the response was invalid or absent, or Qwen disagreed with the strongest lexical hit. Other candidates come next, then the rest. Use the highest applicable tier per assertion. Within a tier rank by the number of missing question or draft terms longer than two characters recovered per additional character. Break ties by cost then position. The word-only arm drops the tiers. The cheapest arm drops the word score too. Skip unaffordable expansions. [Lengths](sizes.csv) record original, compact and expanded costs.

The [projection](../../../scripts/ledger-first/selective_open_graph.py) creates a report linked to its requested assertions, keyed by report and assertion index inside an isolated database. An epoch constraint protects each assertion. Halfway and final reads check visibility, source offsets and exact text against the input. Report sequence is availability time. This does not infer when an event occurred. The [reads](reads.csv) deduplicate across arms within a scope. Python selects the handles and compares the returned bodies byte for byte in the replay. Fictional snapshots use receipt cutoffs. The earlier joint study separately reconstructs vehicle decisions.

## Evaluation and proof boundary

The [offline evaluator](../../../scripts/ledger-first/selective_open_score.py) requires the locked hashes before using references. It reproduces the prior maximum one-to-one word matches and stricter half-content test on both widths. For a negative control rotate reference lists by two questions in the prior sorted order. Count each event equally in totals and each question equally in mean changes. Percentile intervals resample whole conversations 10,000 times using seed 20261218. Multiple exploratory tests, reused data, shared control donors and imperfect citations limit interpretation. [Ordering rows](ordering.csv) · [All citation checks](coverage.csv)

The exploratory [selector](../../../scripts/ledger-first/selective_open_pick.py) indexes visible excerpts, requires two shared terms and ranks by inverse report frequency adjusted for assertion length. [Witness checks](../../../scripts/ledger-first/selective_open_witness.py) distinguish pooling from support on the very line accepted by the prior local judge’s first-unused rule. [Stage audit](../../../scripts/ledger-first/selective_open_trace.py) assigns each pair to the first available pool. Index alignment is assumed only on equal-count questions. [Per-question witnesses](witnesses.csv)

[Four Lean theorems](../../../evidence/identity/SelectiveOpen.lean) establish budget accounting and distinct row indices, containment, preservation of visible character lookups with an immutable source table, and uniqueness of an edit per row. The [runner](../../../evidence/identity/SelectiveOpenMain.lean) checks 16,160 packet variants and 361,011 expansions across alternatives. Python supplies lengths, pointers and source identities. The proof does not cover tokenizer behavior, source truth, ranking quality or the database implementation. Initial Lean compilation and lint issues were corrected before acceptance.

## Reproduction

Use the [private replay prerequisites](../temporal-joint-assignment/methods.md) and completed recursive reports workspace. Python 3.12.16, Lean 4.23.0, macOS arm64. The [new replay](../../../scripts/ledger-first/replay-selective-open.sh) passed 21 tests and compared all 15 public tables byte for byte. No missing packets. Private source text and lookup tables are excluded from publication.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-selective-open.sh "$BASE" "$RECURSIVE" "$AXES" "$NEW"
```
