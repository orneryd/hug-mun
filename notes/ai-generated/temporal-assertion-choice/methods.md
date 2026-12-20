# AI-generated methods · Assertion choice and temporal traversal

Codex · 19 December 2026 · Reused conversations · Independent review pending

[Plan](plan.md) 01122ea · [Prediction seal](seal.csv) 36c349d · [Post hoc loss audit](loss-plan.md) f21b217 · [Undated follow-up](undated-plan.md) 493d54c. Study base [79bd4f3](https://github.com/orneryd/hug-mun/tree/79bd4f3c3e70aecb3f57768e7bc362c9a68a2dcf/notes/ai-generated/temporal-source-witness). Inputs, licenses and hashes follow [BEAM](../beam-full/methods.md), [retrieval windows](../temporal-attention-window/methods.md), [reader and model provenance](../temporal-source-links/methods.md) and [fictional controls](../temporal-agreement/routes-plan.md). No paid calls, new embedding requests or model judge.

## Experimental boundary

The [importer](../../../scripts/ledger-first/choice_ingest.py) ingested the union of previously retrieved user passages by conversation. It checks the 24-turn, 16,000-character windows and inputs against recorded hashes before splitting. It operates on the existing trimmed excerpts with a 1,000-character per-turn cap. It never reads question text. The windows themselves were query-selected. This is not a full-corpus ingestion test.

Split at sentence boundaries, advice suffixes and selected conjunctions. Preserve half-open source offsets within each excerpt. Never divide a recognized date. Keep every recognized calendar mention in its own assertion, including unknown years. Ambiguous, conditional and reported language is flagged with lexical cues. Defaulting unmarked language to occurrence and treating “by” as a deadline can introduce errors. These are candidate statements. They can still contain multiple actions, unresolved references or a missing subject.

The [index](inventory.csv) includes 17,428 BEAM statements from 4,227 distinct turns. Of those, 2,264 contain dates and 145 contain several. The fictional set adds 51 assertions from 20 reports.

## Graph and time

The [graph check](../../../scripts/ledger-first/choice_graph.py) uses the existing [ledger probe](../../../evidence/ledgerprobe/main.go) in a temporary embedded database without automatic linking or embeddings. It writes Turn → CONTAINS → Assertion → MENTIONS_DATE → CivilDate. Every turn key, assertion text, offset, role, uncertainty flag and date list must round-trip before scoring. Ranking reads the identical private serialized ledger. The model never receives graph IDs or labels.

The [calendar projection](../../../scripts/ledger-first/choice_chain.py) maps assertions with exactly one full date to a scoped Day node via DATED. Half-open calendar intervals run from the day ordinal to the next ordinal. A temporal epoch constraint groups them by conversation. Statements on the same day share a node. PRECEDES joins consecutive distinct dates. This calendar index includes plans and qualified reports. Its order does not prove occurrence or causation. No timezone, event duration or report timestamp is inferred.

NornicDB returned 782 DATED links and 512 PRECEDES links across 605 days in 93 conversations. Cypher subtracts the day ordinals on each link. The Python client walks those returned links and sums the differences between selected endpoints. Both windows of a conversation can contribute intermediate day nodes. Those nodes supply no evidence for selection, missing years or verification. Compare every path with direct subtraction. [Graph checksum](graph.csv) · [Day counts](chain.csv) · [Links](arcs.csv)

## Selection and verification

[Reader](../../../scripts/ledger-first/choice_reader.py) builds two event descriptions from question fragments and the cached structured question. Within each frozen window, score assertions by the sum of inverse-frequency weights for matching word stems. Shared words receive quarter weight. Preserve original order on ties. Show up to six positive matches in rank order. Compare the first option with one fresh Qwen request per event. No examples or previous choices in the messages. Single-letter grammar includes U for uncertainty. A single available option can still be declined. Empty lists force U. Both requests combined must fit 16,000 characters, including instructions and questions before template framing. Mean combined input was 618 tokens, maximum 969. [Sizes](sizes.csv) · [Responses](choices.csv)

The [gate](../../../scripts/ledger-first/choice_gate.py) requires distinct selected spans and one full date per assertion. The stricter option also requires unblocked assertions and matching lexical time roles. No cross-assertion date inheritance. For fictional controls use one request per report, then require the selected maneuver to match the deterministic extractor on the original report. Reuse identical single-report predictions at receipt and final review. The vehicle resolver is a prior, separate replay. We did not rerun vehicle identification.

[Five Lean theorems](../../../evidence/identity/AssertionChoice.lean) establish the local approvals, nonzero distinct picks, two supplied day ordinals and their absolute difference, rejection of reused picks and maneuver agreement. [Replay](../../../evidence/identity/AssertionChoiceMain.lean) checks the 400 selector decisions and 20 report decisions against the recorded implementation. It assumes the supplied mapping, date conversion and eligibility flags. It does not prove the splitter, database, language interpretation, reference labels or Qwen correct.

## Scoring and follow-up

The [offline evaluator](../../../scripts/ledger-first/choice_score.py) checks the seal and Lean outputs before opening labels. Original and corrected v1 share outputs. Three existing rubric corrections and 1,997 unchanged probes were checked. Expanded numeric parsing covers 150 questions, including a stricter subset of 121. Count withheld answers as misses. The retrieval proxy requires the two mapped source turns and compatible days. Missing years are compatible for retrieval only. A source-only match can use the wrong clause in the right turn. Intervals resample conversations 10,000 times with seed 20261218. No multiplicity adjustment, new holdout or independent review.

The loss audit uses labels only after selection. Counts follow the first failed stage. The missing-year bound allows any complete mention with the same month and day in the same frozen window, without requiring identity. It never changes answers. The [undated follow-up](../../../scripts/ledger-first/choice_undated.py) recomputes weights over all assertions and alternates the two rankings, starting with dated and skipping duplicates. It checks both budgets, evaluates the first option and reuses the unchanged fictional inputs and control decisions. No fresh model call for that follow-up.

## Reproduction

macOS arm64, Go 1.27.4, system Clang, Lean 4.23.0, Python 3.12.16 and the [prior Python and model environment](../temporal-source-links/methods.md). Integrated NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab with the same package and internal sources and Go manifests as [0c3099b93](https://github.com/orneryd/NornicDB/commit/0c3099b9378c886e12ce375a9bdc92cfdc366f1d). The [replay](../../../scripts/ledger-first/replay-choice.sh) checks those paths, rebuilds the probe, checks the [tests](../../../scripts/ledger-first/test_choice.py), and compares every CSV. Provide the private scratch snapshot and absolute paths.

```sh
export SCRATCH_ROOT CC=/usr/bin/clang CXX=/usr/bin/clang++
bash scripts/ledger-first/replay-choice.sh "$NEW" "$NORNIC_CHECKOUT"
```

For fresh selection use the prior local llama.cpp b11669-620d2225c setup, Qwen3.5 9B Q4_K_M checksum from the linked inventory, a single slot, 8,192-token context, temperature zero, seed 20261219, thinking off, five output tokens maximum. Requests were serial with possible prefix reuse. Run the following in a private directory setup from the repository root. Never overwrite the published seal. Compare request hashes before scoring a separate replication.

```sh
umask 077
mkdir "$FRESH"
python3 scripts/ledger-first/choice_ingest.py "$SCRATCH_ROOT" notes/ai-generated "$FRESH"
python3 scripts/ledger-first/choice_reader.py "$SCRATCH_ROOT" notes/ai-generated "$FRESH"
```
