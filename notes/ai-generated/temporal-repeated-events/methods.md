# AI-generated methods · Repeated events

Codex · 20 December 2026 · Development data reused · Independent review pending

## Basis

Shyam Upadhyay, Nitish Gupta, Christos Christodoulopoulos and Dan Roth, [Revisiting the Evaluation for Cross Document Event Coreference](https://aclanthology.org/C16-1183.pdf#page=2), COLING 2016, p. 1950, accessed 20 December 2026. Their distinction between mentions and events with arguments motivated testing object, place and time together. Their news task does not validate our conversational heuristics. Two private library searches produced no further evidence used here.

[Baseline and prerequisites](https://github.com/orneryd/hug-mun/tree/fcc4ca75ccf12a5a45ced2d25113e3e5e68ebe65/notes/ai-generated/temporal-actor-context) · [BEAM provenance, licenses and hashes](../beam-full/methods.md) · [Earlier inference and matching](../temporal-joint-assignment/methods.md) · [Fictional data](../temporal-agreement/routes-plan.md) · [Implementation at fd19e7f](https://github.com/orneryd/hug-mun/tree/fd19e7f47e9ceee1a2efd6fbdeebac3d09ea8d30/scripts/ledger-first)

We rebuilt the NornicDB report graphs, temporal windows and input layouts. Reused cached BGE-M3 ranks, Luna drafts, earlier Qwen choices used in reopening and local Gemma event comparisons. No new LLM calls or grades. Question text is identical across both rubric versions. Three temporal edits affect no ordering reference. There are 100 conversations and 20 questions per conversation. Our two alternative widths are limits on messages shown. Retrieval can examine a larger index. Each pass has a 16,000-character evidence cap including source labels. The experimental packet replaces the second pass. The first-pass inputs and drafts stay fixed.

## Blind selection

The [primary plan](plan.md) starts with the previous protected three excerpts. The [search](../../../scripts/ledger-first/repeated_search.py) separately scores complete assertions from visible turns and the whole graph. Both use document frequency across the entire conversation, at least two shared normalized terms, and the prior rank bonus from the cached top 24. The word-only comparison omits the bonus. Each line keeps at most one assertion per turn. The query and lines share one allowance. In rank rounds we count each distinct handle and its full text once. No selected assertion failed to fit. Maximum cost was 10,297 characters. The original opening method used its own local frequencies and wording protection, so changing the search also changes ranking.

The [parser](../../../scripts/ledger-first/repeated_parse.py) processed 20,783 distinct candidate, question, draft, control and report strings. This is on-demand extraction over a prebuilt assertion index. Proper nouns in selected prepositional phrases are possible locations. Only a sentence with one verb can give that verb a sentence-level calendar hint. We keep omitted years unset. Denials, uncertainty, bounds and ambiguous dates block a source bonus. The filters can suppress valid actions or miss risks. A passive “by” can look like a deadline. A blocked proposal can still be retrieved lexically. Nothing is promoted to a fact.

The [projection](../../../scripts/ledger-first/role_match_graph.py) writes 13,233 shared-action frames under epoch constraints in isolated NornicDB scopes. It verifies readback at half and final report cutoffs. These are report positions. The [field rule](../../../scripts/ledger-first/repeated_events.py) compares returned frames locally, using an exact normalized action, scope compatibility and no detected conflict. An object and a shared modifier earn one point each, a place two, a weekday one and a month-day one with another for a shared known year. Pick a unique positive maximum or preserve the order. The [fictional run](../../../scripts/ledger-first/role_match_reports.py) also checks pair agreement across every feasible travel history. Independent reports have separate speakers. No real reports were used.

[Seven Lean theorems](../../../evidence/identity/RepeatedActions.lean) characterize positive weight and prove a proposed promotion preserves the original addresses and leaves ties unchanged. [Runtime comparison](../../../evidence/identity/RepeatedActionsMain.lean) checked 41,775 field scores. Python separately checks permutation equality on actual choices. The proof assumes correct flags and winner counts. It cannot prove the English parse, occurrence, event identity or label alignment.

## Coverage and uncertainty

[Evidence allocation](budget-plan.md) ranks candidate assertions per turn by length-normalized inverse document frequency over visible messages using the union of question and draft terms. Whole tries one full assertion per turn in relevance order before filling gaps. Mixed reserves a window up to 32 characters per turn. Short uses 16. Value uses 16 and discounts expansion scores by the square root of additional character cost. Unused space can hold extra statements. [Allocator](../../../scripts/ledger-first/repeated_pack.py) · [Main lock](seal.csv) · [Layout lock](packet-seal.csv) · [Exploratory lock](alternative/packet-seal.csv).

[Same-line support](../../../scripts/ledger-first/repeated_score.py) checks the source group and two reference terms for the same matched draft line. The denominator in the paired mean is each question’s expected event count. Pooled matching allows any selected line to supply evidence. The [strict proxy](../../../scripts/ledger-first/joint_assignment_citations.py) uses at least two and at least half of filtered reference terms. Unrelated ordering references are shifted by two cases. The [content audit](content-plan.md) uses a separate control from the next conversation cyclically by split, category and question position. It removes boilerplate and question words, then intersects normalized reference terms with cited user assertions. Recovery is computed per question among those having any such terms. Only the matched comparison uses the same eligible questions for both target and control. Shared generic words, clipped text and chance matches can distort results. No validation of arithmetic, paraphrase or correctness follows.

[Scoring](../../../scripts/ledger-first/repeated_content.py) checks all 2,000 probes in each version. Citation analysis excludes 289 non-user sets, 209 absent, 41 ambiguous, 16 empty and one missing. A further 88 valid sets have no recoverable target word. Gates for duplicates and abstentions are unchanged. Paired bootstrap uses 10,000 draws over conversations with seed 20261218. Intervals are descriptive and unadjusted. Treat the fictional scenario as one dependent case.

## Replay

Python 3.12.16, [pinned offline parser](../../../scripts/ledger-first/line-evidence-requirements.txt), macOS arm64, Lean 4.23.0 and integrated NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab. Use the baseline’s private prerequisites and absolute paths. The actor input is its extra/protected directory.

```sh
export SCRATCH_ROOT NLP_PYTHON
bash scripts/ledger-first/replay-repeated-events.sh "$BASE" "$AXES" "$PACKETS" "$WINDOWS" "$PROTECTED" "$NEW"
```

Initial scoring stopped on a missing hybrid baseline and an incorrect tuple unpack in the rotated control. We restored the locked baseline and reused the existing rotation function. No choices changed or cases were discarded. The baseline evaluator reproduced the prior tables after refactoring.

A clean replay checked the primary outputs. The two later layouts and content checks ran separately on the rebuilt inputs. The locked layouts, per-question details and summaries reproduced. The added matched-control comparison uses those same details. The combined replay script includes both stages. All 39 focused tests passed. Private layouts, evidence and raw text remain outside Git.
