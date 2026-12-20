# AI-generated methods · Elapsed time and incomplete dates

Codex · 19–20 December 2026 · Offline replay · Independent review pending

Base [orneryd/hug-mun c28c3bf](https://github.com/orneryd/hug-mun/tree/c28c3bf5792cc0a499b6bb4bb33455e566d0c5b4/notes/ai-generated/temporal-date-links). [Plan](plan.md) c4db038, [frozen results](seal.csv) 2794eba. After evaluation, [anchor plan](anchor-plan.md) 4307f5a and [seal](anchor/seal.csv) f98bbb1. [Recombination plan](cross-plan.md) ce57418 and [seal](cross/seal.csv) 5955b8b. Data are reused and the follow-ups exploratory.

## Inputs

Use the [BEAM license and snapshot](../beam-full/methods.md), [input checksums](../temporal-attention-window/results/inventory.csv), [fixed reader and retrieval settings](../temporal-event-requery/methods.md), [original source links](../temporal-date-links/methods.md) and [fictional routes](../temporal-agreement/routes-plan.md). Rebuilt both search views and verified all 2,000 input windows per view under 16,000 characters. Replayed Qwen3.5 9B Q4_K_M selections, one example-free prompt per endpoint, temperature zero, seed 20261219, five tokens maximum. No fresh model, paid, embedding or judge calls.

Mohammad Tavakoli et al., [Beyond a Million Tokens, v2, p. 52](https://arxiv.org/pdf/2510.27246v2#page=52) describe time anchors for bullet pairs. The [question prompt, p. 59](https://arxiv.org/pdf/2510.27246v2#page=59) targets reasoning across sessions. Jing Yu et al., [LazyMem, v2, §F.1 and Table 16](https://arxiv.org/pdf/2607.22690v2#page=24) distinguish retrieval, editing and answer failures, including relative dates tied to the wrong reference. We independently checked the selected source turns, calendar possibilities and numeric answers. [Local catalog](../literature-20261219/catalog.csv). Both accessed 19 December 2026.

## Calendar comparison

[Calendar code](../../../scripts/ledger-first/elapsed.py) preserves explicit years. For one missing year, test the explicit year and adjacent years. For two missing years, test each first year from 2000 through 2399 and second-year offsets −1, 0 and 1. Calendar patterns repeat under the [Gregorian leap rule, Klyne and Newman, RFC 3339 Appendix C](https://www.rfc-editor.org/rfc/rfc3339.html#appendix-C), accessed 19 December 2026. Skip invalid dates. Two January boundaries imply at least 366 elapsed days. Keep one representative per same-year flag and signed difference up to 365 days. Full dates bypass hypothetical limits. The dates used to demonstrate each possibility never become event facts.

[Decision code](../../../scripts/ledger-first/elapsed_trial.py) matches explicit same-year or month phrases and bounded integer day or week offsets within a selected two-date statement or exactly touching spans. It checks absolute distance, not direction. It can miss paraphrases and imply an unjustified connection. The same-message restriction excludes most selected pairs. Date agreement alone cannot validate the actors or the time roles. The conditional columns preserve the earlier role and uncertainty checks. Literal columns omit those checks. Eligibility on missing years follows the earlier partial-year rules. The main integration used [NornicDB day epochs and PRECEDES](../../../scripts/ledger-first/choice_chain.py) via the [scenario walker](../../../scripts/ledger-first/event_year_trial.py). Direct subtraction independently checked every path. Initial, anchor and combination runs used 418, 591 and 504 scenarios respectively.

[Metadata audit](../../../scripts/ledger-first/elapsed_metadata.py) scans the chat and conversation identifiers separately. Literal equality, normalized full dates and matching month/day without year are separate fields. The first parser missed the hyphenated format. The repaired audit checked all 1,789 values. No anchor metadata entered any prediction. The [placement experiment](../../../scripts/ledger-first/elapsed_anchor.py) uses only complete dates in the frozen visible statements. Consider the nearest turn numbers, then the closest of the anchor year and adjacent years. Reject disagreement, ties between years or no valid placement. Clock placement uses a 24-hour candidate set and the nearest explicit or relative observation by receipt, excluding later receipts at arrival.

[Endpoint combinations](../../../scripts/ledger-first/elapsed_cross.py) take the two intact pairs and both crossed pairs, discard missing or identical handles and deduplicate. Rank by count of eligible endpoints, then votes for individual endpoints, then original order. Test the top pair with two eligible endpoints, allowing a provisional 90-day limit for missing years. [Endpoint scoring](../../../scripts/ledger-first/elapsed_cross_score.py) diagnoses new nearest-date errors after prediction. Equivalent source matches require cited turns and compatible days. The upper bound answers only whether the number is among the represented absolute gaps.

[Numeric scoring](../../../scripts/ledger-first/elapsed_score.py) uses original and corrected v1 on the same sealed outputs. The 150 and nested 121 numeric questions use separate parsers. Withholding counts as a miss. Five of 200 temporal questions lack unique source mappings. The 42-question analysis is a reference-selected diagnostic. Paired 95% intervals use 10,000 conversation resamples, seed 20261218, without multiple-comparison correction. The 20 fictional cases examine clocks separately at receipt and final review. Use half-open delay limits and preserve relative times and report-wide exclusions. A failing test caught a trailing space before the next word. Trim only the local parsed value.

## Proof and replay

[Ten Lean theorems](../../../evidence/identity/Elapsed.lean) reuse [EventYear](../../../evidence/identity/EventYear.lean). They cover nonempty support, agreement, rejection of assumptions, refinement, the adjacent-year and 12-hour bounds, source identity and non-reuse. [Executable checks](../../../evidence/identity/ElapsedMain.lean) compare 6,560 calendar and clock decisions, 3,200 placement decisions and 400 candidate sets. Assumptions include correct inputs, extracted roles, day ordinals and completeness of the supplied alternatives. Lean does not certify the parser, calendar generator, database or benchmark answers.

Use the [earlier replay instructions](../temporal-date-links/methods.md) to produce REPLAY and LINKS, with absolute private paths, Python 3.12.16, macOS arm64, Lean 4.23.0 and the same checked database integration. The [script](../../../scripts/ledger-first/replay-elapsed.sh) verifies the frozen files and compares every published CSV.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-elapsed.sh "$REPLAY" "$LINKS" "$NEW"
```
