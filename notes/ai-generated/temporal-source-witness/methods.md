# AI-generated methods · Word and calendar pointers

Codex · 19 December 2026 · Local Qwen3.5 9B · Independent review pending

The [plan](plan.md) at 87c544e predates scoring. Code at bc00e35. Reuse the paired [reader study](https://github.com/orneryd/hug-mun/tree/81177b510fa9f7d449632598f90e58a4c9873535/notes/ai-generated/temporal-source-links), including the [model checksum, environment, source audit, data and rubric provenance](../temporal-source-links/methods.md), [BEAM inputs and licensing](../beam-full/methods.md), [joint selector](../temporal-attention-window/methods.md) and [fictional controls](../temporal-agreement/routes-plan.md). Reuse the published timeline and linked reader responses. Original and corrected v1 use the same questions and outputs. The correction test verifies three edits and 1,997 unchanged probes.

## From a citation to a duration

1. Reconstruct all 220 earlier linked requests and require matching hashes before transforming each. Retain the fixed 24-turn, 16,000-character retrieval setting. No extra passages, inference during ingestion, new search or database change. No new judge or paid API. The 200 temporal questions draw on previously studied conversations.
2. [Number each word and date](../../../scripts/ledger-first/witness_reader.py) in the selected user excerpts. Remove the suggested duration. Ask for one role, word number and date number per slot, or an abstention. For example, O4/1 refers to occurrence, word four, first date in the cited turn. On the fictional reports, remove the precomputed maneuver and request a movement word number or zero. This changes the prompt, generation task, available hints and actual lengths relative to the reader. [Input counts](sizes.csv)
3. [Validate each pointer](../../../scripts/ledger-first/witness_gate.py) against offsets in that exact turn. The pointer comparison requires a parseable response, in-bounds word and date, calendar equality with the selected slot and explicit year. It does not yet check the meaning of the word. The baseline calendar comparison simply subtracts the two complete candidate dates.
4. The stricter check also requires the cited word to share a stem with the endpoint from the original question or its cached structured interpretation. Reject competing dates in the local sentence, a conjunction between word and date, a flagged condition or uncertainty, and identical date offsets in one turn. Compare the model role with cues in the source and request. Deadline cues take precedence over scheduling cues. Unmarked language defaults to occurrence. This heuristic can still accept the wrong actor or action. Two separate mentions can repeat one report. [Per-slot first rejection](answers.csv)
5. Compute absolute days by calendar subtraction. Only code calculates this value. [Offline scoring](../../../scripts/ledger-first/witness_score.py) checks the seal and reproduces the earlier reader totals before comparing exact days. Withholding counts as a miss. Report both numeric label parsers separately. [Paired comparisons](paired.csv) subtract each comparator from strict verification and use 10,000 conversation resamples with seed 20261218. No multiplicity adjustment. The small number of accepted answers limits inference about error risk.

## What Lean checks

[Five theorems](../../../evidence/identity/SourceWitness.lean) require both local approvals and distinct keys for an accepted pair, establish the result from two supplied day ordinals, reject a reused key, establish symmetry and require a unique matching literal for a nonzero maneuver. The [runner](../../../evidence/identity/SourceWitnessMain.lean) consumes the parser's optional ordinals, turn and offset keys, local decision flags and report codes. It checks the composition of those decisions against Python. Date parsing, calendar conversion, linguistic correctness, identity and factual truth remain assumptions.

[Synthetic tests](../../../scripts/ledger-first/test_witness.py) include a leap day, repeated dates, withheld years, cancellation, a deadline, a plan, wrong actions, quotation and negation. During development the single-sentence rule incorrectly let a repair take the date of a later sale joined by “and”. We added a conservative check for “and”, “then” or “while” between the cited word and date before sealing. Some legitimate compound descriptions will also fail.

## Replay

Use the preceding [reader environment](../temporal-source-links/methods.md), Python 3.12.16 and Lean 4.23.0 on macOS arm64. The [offline replay](../../../scripts/ledger-first/replay-witness.sh) uses the private snapshot and archived numeric pointers. It regenerates the overlay, checks the theorem inventory and compares every decision and result file. Use a new directory.

```sh
export SCRATCH_ROOT
bash scripts/ledger-first/replay-witness.sh "$NEW"
```

For independent generation start the same loopback-only llama.cpp b11669-620d2225c server with the same Q4_K_M file. Use a fresh private directory, one serial request per question or report, no thinking, temperature zero, seed 20261219, 24 output tokens maximum. Server prefix reuse is possible. The 16,000-character cap includes the system and user content before template framing. The server context is 8,192 tokens. Validate all hashes before reusing outputs. Archive different generations as separate replications.

```sh
umask 077
mkdir "$FRESH"
python3 scripts/ledger-first/witness_reader.py "$SCRATCH_ROOT" notes/ai-generated "$FRESH"
python3 scripts/ledger-first/witness_gate.py "$SCRATCH_ROOT" notes/ai-generated "$FRESH"
```

## Diagnostic after scoring

The [primary seal](seal.csv) at 282c5b2 preceded scoring. After inspecting the failure we recorded a separate [diagnostic plan](diagnostic-plan.md) at 55afb18. The [diagnostic](../../../scripts/ledger-first/witness_diagnostic.py) changes the example only. The first 20 previously inspected requests retain their original predictions as the control. On a fresh instance of the same model we alternate which variation goes first by question. The two variations substitute seven for four in the paired example or remove that example. Count exact outputs and abstentions in [the paired sample](examples.csv). This measures sensitivity on one convenience slice. Server restart and prefix reuse may also affect results.

For the structural bound, enumerate every non-date word and each of the three roles at each matching complete calendar mention in the selected excerpts. Test whether at least one distinct pair could pass. All such paths have the same candidate dates, so the resulting duration is fixed without looking at labels. [Offline counts](../../../scripts/ledger-first/witness_diagnostic_score.py) then use the calendar comparison to count possible right and wrong answers. This upper bound permits a choice of any passing word. It is not an observed reader performance.

To repeat the two fresh variations with the same local server, use a new private directory as the third argument. Passing an archived examples.csv as a fourth argument instead verifies request hashes and skips generation. The offline replay also rebuilds the structural bound and checks all four diagnostic files.

```sh
mkdir "$DIAG"
python3 scripts/ledger-first/witness_diagnostic.py "$SCRATCH_ROOT" notes/ai-generated "$DIAG"
python3 scripts/ledger-first/witness_diagnostic_score.py notes/ai-generated/temporal-source-witness "$DIAG"
```
