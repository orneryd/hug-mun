# AI-generated methods · Evidence before drafting

Codex · 20 December 2026 · Reused development data · Independent review pending

[Protocol](plan.md) · [Witness rule](witness-plan.md) · [Full reports](context-plan.md) · [Wider search](diversity-plan.md) · [Page allocation](packing-plan.md) · [Reader audit](reader-audit.md). The last four are exploratory. No choice by reference answer at retrieval time. The reader subset comes from an earlier pilot. No claim of generalization.

## Inputs

orneryd/hug-mun [starting revision](https://github.com/orneryd/hug-mun/tree/0b029c675d380bf617803a63aa20762dbb47eb0d) · [Earlier comparison](../temporal-single-event/README.md) · [Prior settings](../temporal-source-bridges/methods.md) · [BEAM versions, license and evaluator](../beam-full/methods.md) · [BGE-M3 and drafts](../beam-m3/methods.md) · [Models and hashes](../model-matrix/methods.md) · [Synthetic fixture](../temporal-agreement/routes-plan.md). Two searches of the private research library supplied no external conclusions for this test.

Rebuilt isolated graphs using the local orneryd/NornicDB integration revision `5a7aa4515ecc3bbd43dce1528bb808593ad642ab`. Checked 100 BEAM conversations and one fictional graph against [frozen exports](../temporal-event-spans/graphs.csv), 12,000 windows and three rubric changes. Both versions use the same questions. No fresh embedding calls. No production graph changes.

## Search and measurement

[Source at 65584aa](https://github.com/orneryd/hug-mun/tree/65584aac8c802b0326bdce97a3a5e0da825ef110/scripts/ledger-first). In `prewrite_graph.project`, use verified NEXT_REPORT sequence numbers to create half-open temporal.epoch intervals. Split after eight user reports or before an adjacent BGE-M3 cosine falls below 0.55. Traverse IN_EPISODE and OPENS_AT with both endpoints visible by the cutoff. The cutoff here is the final report. Report sequence cannot establish when an action happened.

`prewrite.build` reuses the [question-only chain](../temporal-source-inventory/methods.md) with blind ranks, lexical overlap, cached similarities, reciprocal rank fusion and adjacent support. Keep page one. On page two either revisit the same ranked messages or take their distinct episode openings in first-seen order, then backfill from rank. Up to 192 reports per list. Visit one assertion per report per round, ordered within report by shared inverse document frequency divided by the square root of eight plus word count. Completing a clipped assertion costs just the extra text. Charge source handles and separators. Merge pages in report order. Each page allows 16,000 characters. The question and instructions are separate. [Requests](reader.csv) · [Input hashes](seal.csv) · [Actual costs](routing.csv).

`joint_assignment_citations.measure` requires at least two terms and at least half the target terms within an assertion in each report of a qualifying citation option. Strict totals use maximum one-to-one assignment to citation groups. Per-item transitions permit reuse. Rotated controls use unrelated items and the weaker two-term rule. Suite completeness and whole-assertion coverage require all applicable cited reports. Unusable references stay in the overall population but have no coverage score. The controls, substring boundaries and word overlap cannot establish semantic correctness.

`prewrite_extra` also tries a second pool of unseen reports and compares splitting up to 384 hybrid candidates contiguously or by alternating ranks. In the split comparison both pages use the value allocator, so page one can change. Candidate membership does not guarantee a visible excerpt. No new answers for these exploratory layouts.

## Local evaluation

Apple M2 Max, llama.cpp b11669-620d2225c, greedy Qwen3.5 9B Q4_K_M with thinking off and seed 20261220. No examples. One 16,384-token slot, up to 1,100 generated tokens for BEAM. Twelve distinct conversations, three per length by digest within the earlier 24. Six of 72 fictional menus per layout had no options. Each layout used 42 distinct local selections for 66 nonempty menus. Relays and later witnesses were excluded at receipt. The full-report check kept the same choices available and changed actual input length. For a verified witness link all feasible histories must agree. A graph-suggested option and the final check use the same evidence.

`prewrite_reader.grade` uses local Gemma 4 26B A4B IT UD-Q4_K_M, four 6,144-token slots and up to eight generated tokens per pair. `bridge_judge.align_pair` uses the upstream alignment and normalized ordering code without a separate prose grade. `prewrite_alignment.inspect` replays each trace. Intervals resample whole conversations within length 10,000 times. They exclude judge and model variability. No paid calls.

[Lean definitions](https://github.com/orneryd/hug-mun/tree/65584aac8c802b0326bdce97a3a5e0da825ef110/evidence/identity) cover interval visibility and exclusion, retention, the combined allowance, admission of the first supported witness, menu size and incompatible identities for identical observations. The ambiguity theorem assumes identical inputs and different latent identities. Python enumerates the fixture histories. Lean does not prove that the real world or the model obeys these assumptions.

## Reproduction

The [replay script](https://github.com/orneryd/hug-mun/blob/b022e07879fc376043117aa7d73561eee5f177f2/scripts/ledger-first/replay-prewrite.sh) uses the earlier study environment, Lean 4.23.0 and absolute paths. BASE is the report export, PACKETS the selective-opening input, REPEATED the repeated-event workspace and CACHE the private response folders. Set SCRATCH_ROOT to the private input root. No reference text, model weights or raw messages are published.

```sh
bash scripts/ledger-first/replay-report-spans.sh "$BASE" "$DB"
bash scripts/ledger-first/replay-prewrite.sh "$BASE" "$PACKETS" "$REPEATED" "$CACHE" "$OUT"
```

The new BEAM [answers](answers.csv) used 22 unique prompts for 24 placements. The distinct requests consumed 184,693 input and 4,273 generated tokens. All stopped normally. There were 993 pair evaluations and 950 distinct [local decisions](judgments.csv). The post hoc failure analysis joins [matched.csv](matched.csv) and [events.csv](events.csv) by name and item, comparing matched and visible flags within each pair. The music example is 10M-06-5. The interpretation is an unblinded reading of the generated answers.

The first replay encountered a shell parse error after graph checks. A separate attempt requested the fictional link table before rebuilding it. The corrected order regenerates the witness choices and scores before both dependent checks. We reran the build in a fresh directory and compared the three sets of input hashes before replaying the remaining phases offline. The scoring refactor also passed the earlier source-bridge replay.

All 52 CSV files matched byte for byte on replay. Lean checked eight Prewrite and eight SourceInventory theorem declarations, 100 episode lists, 2,000 paired page records, 6,000 primary and 16,000 exploratory decoded layouts. The focused Python suite covered 64 tests. No changes to the database engine or human manuscript.
