# AI-generated methods · Which links survive?

Codex · 20 December 2026 · Exploratory development tests · Independent review pending

[Findings](README.md) · [Primary protocol](plan.md) · [Per-report reservation](reservation.md) · [Earlier question scoring](early.md) · [Synthetic sensitivity test](sensitivity.md)

## Sources

Use the [previous integrated probes, pinned branches and data](../find-prior/methods.md), [BEAM provenance](../beam-full/methods.md), [BGE-M3 cache](../beam-m3/methods.md) and [fictional routes](../temporal-agreement/routes-plan.md). The unchanged Hug-Mun base was [22f72a0](https://github.com/orneryd/hug-mun/tree/22f72a0c625a21b976baf8b2d0f8917e0675c82f). We reused its [claim projection and guided procedure](../../../scripts/find-prior/main.go), [packet writer](../../../scripts/find-prior/packet.py) and [original and corrected scorer](../../../scripts/find-prior/prior_score.py). No model API calls or new embeddings.

Jiale Han, Austin Cheung, Yubai Wei, Zheng Yu, Xusheng Wang, Bing Zhu and Yi Yang, [RAG Meets Temporal Graphs: Time-Sensitive Modeling and Retrieval for Evolving Knowledge](https://arxiv.org/pdf/2510.13590v1#page=2), v1, page 2. The paper keeps repeated relations distinct and connects them to time nodes. Our test preserves separate reports and checks only their observed fields. It does not build the paper’s time hierarchy.

Martin Pavlíček, Martin Kotyrba and Eva Volná, [When Does Structure Earn Its Cost? Graph Paths, Model-Guided Flat Search and the Judge in Multi-Hop Fact-Checking](https://arxiv.org/pdf/2612.21944v1#page=15), v1, page 15, sections 6.2–6.3. Their distinction between nominating a path and keeping it motivated the reservation follow-up. Their warning about undecidable claims motivates counting forced errors separately. This is a different task and our reserved unit is a link per report. Both papers were consulted locally on 20 December 2026.

## Inputs and chronology

Use [source_text.py](../../../scripts/claim-paths/source_text.py) to check the earlier rank locks and collect the exact pooled documents. The 43,241 distinct user reports across 100 conversations are truncated at 2,200 characters for parsing. Parse all 2,000 questions independently. BGE-M3 vectors include the earlier reply prefix, and the shared-term check can use the full user turn. All 20 fictional reports are parsed. Exclude two relays before linking and scoring.

[spaCy 3.8.21 and en_core_web_sm 3.8.0](../../../scripts/events/parser-requirements.txt) produced [private token offsets, lemmas, syntactic attachments and entity tags](../../../scripts/claim-paths/parse_local.py). See [input hashes](inputs.csv). Each token attaches to the nearest governing verb or root. A group’s stored offsets bound its tokens and may enclose an embedded clause. The bounds alone do not establish continuous support. Neither answers nor rubric labels enter collection.

[Link construction](../../../scripts/claim-paths/linkage.py) uses [the existing alias table](../../../scripts/ledger-first/role_match_parse.py). An eligible report pair shares an alphabetic user term. For a structured match, at least one clause pair must share a normalized noun or proper noun. Reject the clause pair when both have explicit, disjoint actor sets or disjoint years. Actor cues are proper-name subjects or possessors. Years require a DATE-tagged four-digit token. These are proxies. They do not resolve pronouns or prove that the year modifies the event. Actor names can themselves be shared anchors, allowing different objects to match.

[Collect](../../../scripts/claim-paths/collect.py) evaluates each previous pool at its final report cutoff. This is a lazy experiment on a question-dependent pool, not a fully materialized ingestion index. Every candidate points to a strictly earlier report. ASSERTS edges are joined by projected relationship links, not native hyperedges. The experimental guided procedure checks each leading pair against the link reader in a fresh in-memory NornicDB. No trusted writes occur here. The [constrained amendment experiment](../find-prior/README.md) remains separate. AttentionIndex and the field vote were off.

## Ranking

The primary score sums vector cosine, Dice overlap for the reports and the strongest eligible clause match. That match adds noun Dice, 0.5 for a shared action, 0.25 each for matching actor and year, and 0.1 if neither clause contains a risk cue. No membership in a benchmark category affects these weights. The first control drops clause requirements and clause points. The total link limit equals the previous count for each question.

- **Primary** allocates that limit across the whole pool.
- **Focused** takes at most four of those links using question similarity to both reports, weighted query-term coverage across their union and the weaker endpoint’s coverage.
- **Reserved** retains the best original link per source with any links and reallocates only its second slot if possible. A retained original link can fail the new field checks. It remains provisional.
- **Early** applies the focused score before the global limit and takes four. Break ties by the primary score.
- **RRF** also chooses four early. Replace the two cosine scores with a sum over both endpoint ranks in both seed and ordinary retrieval lists, using 1/(5 + one-based rank) for each appearance. Multiply term coverage by 0.05. This changes two factors relative to Early.

Ordinary retrieval matched the prior rank exactly for every question. In each directory Joint means the structured graph and Recent is the reused probe slot for the paired control. In this study Recent uses pooled text similarity, not adjacent turns. The query-dependent controls also use the extracted query and report terms. Destination tests the structured graph with destination-only scoring. A missing BEAM path falls back to ordinary retrieval. The [per-question outcomes](primary/paths.csv) record each method’s path availability. All packet arms retain at least one excerpt per prior source and count characters including handles.

## Evaluation

For each variant, seal the ranking and packet edits before scoring against the two existing rubric views. Preserve the prior exclusions and original rubrics. Primary pairs cover 180 distinct-source updates across 99 conversations. Complete user-citation coverage covers 1,444 questions, including 189 updates. The [paired analysis](../../../scripts/claim-paths/audit_paths.py) uses the previous stratified conversation bootstrap with 10,000 draws, seed 20261220. The intervals are exploratory. The same cases guided follow-ups, with no multiplicity adjustment.

[Missing link audit](../../../scripts/claim-paths/diagnose.py) examines the known cited pairs **after** sealing. It checks whether any ordered pair from the two sets passes each gate. Its results cannot be used as a routing feature. The first test and follow-ups were not independent. A citation match tests provenance, not truth or sufficiency.

[Vehicle tests](../../../scripts/claim-paths/vehicles.py) rerun arrival and final cutoffs with initial anchors, the earlier zero-mismatch travel solver, fixed 16,000-character ceiling and hashed vectors. Use twice the available report count as the pooled edge limit. Reservation takes up to two earlier neighbors per report. RRF uses ordinary ranks only. Query with the original earlier report. No fallback counts as a solver hit. Require the two reports together. Contributor links were produced by feasible-set shrinkage, never by looking at the identity key.

[Contrasts](../../../scripts/claim-paths/contrasts.py) reuse [20 examples](../temporal-role-match/contrasts.csv) and the [earlier independent role checks](../../../scripts/ledger-first/role_match.py). For the search controls the query becomes the latest claim with up to two links. The unique check evaluates every eligible candidate, so it can disagree with top-one retrieval. [Name substitution](../../../scripts/claim-paths/name_test.py) bypasses lexical preselection and consistently renames one synthetic participant. [Calendar examples](calendar.csv) test [a proposed hint](../../../scripts/claim-paths/calendar_probe.py) separately. They are hand-authored diagnostics, never written into BEAM or the fictional reports.

## Verification and replay

[Six Lean statements](../../../evidence/identity/ClaimPaths.lean) cover a required shared anchor, incompatibility of known disjoint fields, actor and year conflicts, a counterexample to transitive compatibility through missing fields and exclusion of unique selection under ambiguity. [Axiom check](../../../evidence/identity/CheckClaimPaths.lean) passed with Lean 4.23.0. These statements concern a mathematical model of eligibility only. [Unit checks](../../../scripts/claim-paths/test_links.py) cover clause boundaries, missing fields, reservation and strict report order.

Use the [previous environment](../find-prior/methods.md), the parser environment above, an absolute private scratch root and the prior sealed rank directory with its compiled probes. The [script](../../../scripts/claim-paths/replay.sh) requires an unused output directory. Raw messages and parser dumps remain private.

```sh
bash scripts/claim-paths/replay.sh "$SCRATCH_ROOT" "$FIND_PRIOR_RUN" "$PARSER_PYTHON" "$NEW_OUTPUT"
```

The first text export attempted to use a relay field absent from the raw CSV. The successful export retained all fictional texts and deferred exclusion to the existing decoder. No partial input was scored. Fresh replay of the first two conversations in every variant matched all 200 ranking records byte for byte. No second complete retrieval run or official answer grading was performed.
