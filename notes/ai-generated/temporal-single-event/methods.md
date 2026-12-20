# AI-generated methods · Choosing one source for each event

Codex · 20 December 2026 · Local development experiment · Independent review pending

[Protocol](plan.md) · [Additional diagnostic](audit.md) · [Dataset and evaluator](../beam-full/methods.md) · [First-pass Luna and BGE-M3](../beam-m3/methods.md) · [Historical alignment](../temporal-timeline-axes/methods.md) · [Fictional observations](../temporal-agreement/routes-plan.md). See [source-search methods](../temporal-source-bridges/methods.md) for the isolated NornicDB integration revision, local machine, model provenance and build. No additional external claim was drawn from the private paper search.

## Ingestion and question handling

The [source splitter](https://github.com/orneryd/hug-mun/blob/7e41476f64898f50bc02851b85b5572d71f9441e/scripts/ledger-first/single_event.py) reads freshly rebuilt graph exports. Each Report already has a sequence epoch, ordered NEXT_REPORT links and CONTAINS links to EventSpan records. The additional pass splits before a connective followed by a likely subject. Each child stores an exact text slice, the original offsets and its parent index. A connective stays with the second clause. This is a heuristic. It can split a phrase without a second verb or leave multiple actions together. The source and parent qualifications remain available for review. A selection never changes the ledger or establishes an occurrence.

Ingestion precedes questions. **Selection happens at query time.** We reused the 234 automatically routed first-pass drafts and checked the input hash against the [prior lock](../temporal-timeline-axes/seal.csv). Each draft line proposes one event. Search the whole conversation with [index and match](../../../scripts/ledger-first/timeline_axes.py). Keep the best source per report sharing at least two stems, then up to three reports ranked by weighted overlap. Run this independently on parent spans and finer assertions. Qwen sees the finer options in discussion order, without the lexical ranks, adjacent lines, question, reference answers, source IDs or examples.

Use the saved first pass with up to 16,000 evidence characters. The next 16,000 characters include all repeated prompts, serialized options and handles in the message content. Split remaining allowance evenly across remaining lines. Skip an overlong candidate without clipping it. The largest combined second pass used 14,760 characters. Token counts differ and inference work grows with the number of separate calls. Greedy Qwen3.5 9B Q4_K_M, local llama.cpp b11669-620d2225c, one 12,288-token slot, seed 20261220, thinking disabled. Up to eight output tokens constrained to one valid letter or X. Every request is independent. Empty menus skip the call. Identical prompts reuse cached outputs. All intermediate prompts and generations remain private.

[Input inventory](inputs.csv) · [Graph counts](ingest.csv) · [Request hashes](inputs-lock.csv) · [Response hashes](reader.csv) · [Output lock](lock.csv)

## Scoring

The [graph projection](https://github.com/orneryd/hug-mun/blob/c0ea85ad2c01b1c53ad3b61cf8c6b44ac712b005/scripts/ledger-first/single_graph.py) uses [timeline_axes_graph.graph](../../../scripts/ledger-first/timeline_axes_graph.py) to write provisional DraftLine → SUGGESTS → Evidence edges and return selected lines in report and offset order. Python puts them into the occupied positions, leaving unassigned lines fixed. Report order answers a discussion-order question. It cannot determine when a reported event actually happened.

[Evaluation](https://github.com/orneryd/hug-mun/tree/5c4a401a4258ef00af51cd6f9644f651162d1f41/scripts/ledger-first) checks 2,000 questions against both rubrics, replays the original judge calls from the read-only event cache on 200 ordering questions, checks the recorded scores and holds the equivalence mapping fixed through permutations. The corrected overlay changes three duration rubrics and no ordering targets. The other questions receive a routing audit only. The previous grouped Qwen study used different prompt wording, source prefixes and a shared context. The contrast with that study cannot isolate batching. The matched comparison here is first ranked versus local selection on the same finer options.

Strict support counts distinct cited groups via maximum matching. A valid option must have at least two and at least half the expected terms within a single assertion from each required source. For the menu ceiling allow all offered statements. The [audit](../../../scripts/ledger-first/single_audit.py) separately considers each uniquely aligned line and all citation groups without claiming true semantic attribution. These proxies may miss paraphrases and may match the wrong event. Intervals use 10,000 paired conversation resamples within length, seed 20261220. The same conversations have been used in earlier analyses.

The fictional test uses a full observation as the proposed event, keeping the same total allowance. The other visible direct reports supply candidates. Relays and the target are excluded. We compare each choice with the graph at that time, accepting a link under the strict policy only when all compatible histories agree. The graph does not feed labels to Qwen. Only the evaluator reads the synthetic key.

## Verification

[SingleEvent and TimelineAxes](https://github.com/orneryd/hug-mun/tree/c0ea85ad2c01b1c53ad3b61cf8c6b44ac712b005/evidence/identity) use Lean 4.23.0. The six new theorems cover abstention, invalid indices, menu membership with a nonempty visible span, uniqueness per choice, exclusion of future evidence and arithmetic containment of source slices. Uniqueness is local to one event. Different proposals can point to the same assertion. The nine prior results include permutation invariants conditional on validity. Runtime checks independently reconstruct the choice and validate stable order from supplied addresses. Python checks substring equality. No theorem proves the linguistic split, actor, timestamp, alignment or real-world identity.

[Offline replay](../../../scripts/ledger-first/replay-single-event.sh) requires the private caches, Python environment and SCRATCH_ROOT from the preceding experiments. Use absolute paths and a new output directory.

```sh
bash scripts/ledger-first/replay-single-event.sh "$BASE" "$PACKETS" "$REPEATED" "$CACHE" "$OUT"
```

The [post hoc first-pass check](first-pass.md) uses [single_first.visible](https://github.com/orneryd/hug-mun/blob/ad33ce1ac0cfa7012d0918b9564beff64d337321/scripts/ledger-first/single_first.py). Rebuild the tagged packets using the original ranks and check the request hashes and exact responses against the read-only Luna cache. Reconstruct visible text offsets within each original user span. Include only visible terms also found in the full span. Exclude markup, dates added by the packer and assistant replies. The [input and menu audit](audit.md) uses the same strict threshold. Actual wording matches need human validation.

There were 1,757 opportunities including fictional targets, 91 empty menus, six reused requests and 1,660 fresh local completions. They used 264,674 input and 3,320 output tokens. All returned normally. Lean checked the 1,757 decisions including abstentions and 702 permutations. No live Luna, paid judge or external inference was used.
