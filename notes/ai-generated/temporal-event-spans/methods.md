# AI-generated methods · Report sequence and event evidence

Codex · 19 December 2026 · Reused conversations and model cache · Independent review pending

The [initial plan](plan.md) was recorded at 4006230 and the [first seal](seal.csv) at d05c460. After reviewing the five retrieval conditions we added a [date reservation](reserve-plan.md) at 3c32f74 and [extended seal](extended.csv) at 19e8b88. The [reader comparison](answer-plan.md) at bbbe8d5 follows both. Loss attribution is descriptive. No independent test split, paid calls or new official grades.

## Inputs

Baseline [orneryd/hug-mun 8a5cecc](https://github.com/orneryd/hug-mun/tree/8a5cecc46a106a6fea9868fa0f2c37a39ed26191/notes/ai-generated/temporal-dual-evidence). Follow its [input provenance](../temporal-dual-evidence/methods.md), [BEAM snapshot and license](../beam-full/methods.md), [BGE-M3 dataset](../beam-m3/methods.md), [conversation and vector checksums](../temporal-attention-window/results/inventory.csv), [reader settings](../temporal-assertion-choice/methods.md) and [fictional route definitions](../temporal-agreement/routes-plan.md). This is a local offline research study. The public artifacts omit conversation text, private inputs and weights.

## From text to the graph

[span_graph.py](../../../scripts/ledger-first/span_graph.py) loads all 163,559 user turns, each matched to the stripped BEAM user message, before ranking. Apply the existing [splitter](../../../scripts/ledger-first/choice_ingest.py) to the full message with half-open offsets. Retain the original assertion, lexical role, caution flag and civil date candidates. The parser can miss corrections, accept a sentence fragment or combine several events. The assertion count is not a count of distinct events.

Use one temporary database per conversation and one for fiction. NornicDB integration 5a7aa4515ecc3bbd43dce1528bb808593ad642ab has package and module parity with 0c3099b9378c886e12ce375a9bdc92cfdc366f1d. The [probe](../../../evidence/ledgerprobe/main.go) disables automatic embeddings, automatic links and asynchronous writes. Report.seq is a source ordinal. The interval [seq, seq + 1) occupies one position on a logical report timeline. No occurrence date follows from the ordinal.

The first import installed the temporal constraint before writing. It was stopped on 10M-01 after sampling showed constraint validation reading temporal history. The completed run bulk-loaded reports under a node key before adding the epoch constraint and linking successive reports. The 21 overlapping exports matched exactly. This is not a speed comparison. Cypher returned every report, NEXT_REPORT link and CONTAINS assertion. The client walked the links, checked exact offsets, body, roles, flags and dates, then cached the verified projection. Search runs in Python over these exports. No product change or live database reranker is implied.

## What reached each reader

[span_read.py](../../../scripts/ledger-first/span_read.py) starts with the frozen hybrid top 24. For wider comparisons preserve that prefix and append exact dense hits in decreasing BGE-M3 dot product order, breaking ties by position, deduplicating and stopping at 192. Cached vectors describe turns with short assistant context. No assertion embedding or training. The wider conditions relax the turn limit and preserve the 16,000-character ceiling. Original passages include assistant text and the compact comparisons use user text only.

- **hybrid** reproduces the original excerpts and counts only complete statements within each visible user prefix.
- **same24** uses complete statements from those 24 candidates. **wide24** chooses 24 of the wider pool by their best query term overlap, so it changes ranking too.
- **whole** packs complete user turns from the wider pool. Skip oversized records and keep scanning.
- **compact** ranks each turn’s statements by distinct normalized query terms shared, ties in source order. Select one per turn before trying the next round. Skip statements that do not fit. Each line includes the turn, offsets and newline. Render in graph report order.
- **reserve** first keeps all complete dated statements from the hybrid user excerpts, then follows compact without repeats. This protects calendar mentions, including uncertain or planned ones. It does not certify them. One follow-up serialization attempt failed from a reused variable name. The corrected run rebuilt the initial hashes before any follow-up scoring.

## Outcomes and limits

[span_score.py](../../../scripts/ledger-first/span_score.py) checks both seals via the replay. An ordering group needs any listed source with a complete alphanumeric statement. For a duplicated source ID require all occurrences. The ordering diagnostic takes the earliest fully represented alternative, using its last occurrence for repeated IDs. Count pairs in listed order, reversed, tied or unavailable. This measures the order of cited reports. It is not the official answer matcher or a claim about occurrence order. A group can count without the exact detail. For 108 questions with equally many string rubric items and groups, also require at least one common normalized term longer than two characters. Positional alignment and term overlap are weak assumptions.

The [loss audit](../../../scripts/ledger-first/report_losses.py) partitions 2,745 groups by mapping, search pool and packing. The whole-text term comparison looks into the complete retained turns after evaluation. It is an availability diagnostic outside the reader budget. The [suite audit](suite.csv) repeats the [prior eligibility rule](../temporal-dual-evidence/methods.md) on 1,444 questions with uniquely mapped user sources. This stricter metric requires all citations. The two scoring views share the same questions and passages. Intervals use 10,000 paired conversation resamples, seed 20261218. They are exploratory with multiple comparisons.

## Downstream checks

[report_answers.py](../../../scripts/ledger-first/report_answers.py) sends one independent request per endpoint using the prior cached question interpretation and at most six dated statements from that view. Compare first rank with Qwen3.5 9B Q4_K_M locally. Temperature zero, seed 20261219, thinking off, five tokens, one slot, 8,192-token model context. Of 800 decisions, 91 reused prior matching request hashes and 30 reused the same new requests. The 679 fresh calls were serial. The largest pair of prompts used 5,964 characters including instructions. The model did not read the entire window.

[report_dates.py](../../../scripts/ledger-first/report_dates.py) makes a separate graph projection of visible dates per question and arm. NornicDB links unique full-day assertions to Day nodes and PRECEDES links. Check every computable distance by summing the links, direct subtraction and Lean. Strict acceptance requires distinct spans, one explicit full date each, no caution flag and matching role. The [offline scorer](../../../scripts/ledger-first/report_answer_score.py) compares one frozen prediction set with original and corrected v1. Only three rubric items change. A number can be correct for the wrong reason. The mapped source and day check is separate.

All six policies retained all fictional statements available at each report’s receipt and after later evidence. The report ordering uses receipt sequence in this fixture. Recheck the prior frozen Qwen maneuver choices on the new spans, require literal agreement with each original report, and rescore [prior vehicle decisions](../temporal-origin-intersection/early/distinct.csv). No new police inference.

## Proof and replay

[ReportSpans.lean](../../../evidence/identity/ReportSpans.lean) proves that accepted ordinal lists are in range, strictly increasing and unique. Every returned item belongs to the fixed source bank. The executable checks 12,000 windows, including their supplied character counts. Python checks the rendering, offsets and turn-local indices. [AssertionChoice.lean](../../../evidence/identity/AssertionChoice.lean) covers duration acceptance and report agreement. These proofs assume correct inputs. They cannot verify the interpretation of language.

Use the pinned private snapshot and tools above with Lean 4.23.0. Choose a new private output directory. No server is required for frozen replay.

```sh
export SCRATCH_ROOT CC=/usr/bin/clang CXX=/usr/bin/clang++
bash scripts/ledger-first/replay-report-spans.sh "$NEW" "$NORNIC_CHECKOUT"
bash scripts/ledger-first/replay-report-answers.sh "$NEW"
```

The [answer seal](answer-seal.csv) was committed at 5d5075f. No invalid Qwen outputs were recorded. The calendar graph linked 2,455 dated assertions to 1,867 distinct day nodes in 344 reader windows, with 1,523 PRECEDES links. Lean and the client agreed on 800 selector pairs and the 20 movement decisions. The fresh source replay began before the descriptive loss step was added to the script. Its first comparison stopped at that missing table. We ran the loss step on those rebuilt graphs and compared every source table successfully, then replayed the answer stage. The current script includes that step.
