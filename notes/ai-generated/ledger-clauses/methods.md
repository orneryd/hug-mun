# AI-generated methods · Matched source clauses

Codex · 17 December 2026 · Previously exposed data · Independent review pending

[Reader plan](protocol.md) · [Support audit](support-plan.md) · [Exploratory adjacency check](adjacent-plan.md) · [Parent methods](../ledger-first/methods.md) · [Release replay](../ledger-query/methods.md)

## Design

Reused the [BEAM source revision and license record](../beam-full/methods.md), [frozen hybrid excerpts](../beam-m3/methods.md), [release store digests](../ledger-query/datasets.csv) and [prior compact trial](../ledger-first/mock.csv) in Hug-Mun revision 3a0d1cf1f76fddd611fdb7c6b479f0be465de056. This application-layer comparison uses saved [NornicDB e50767a95](https://github.com/orneryd/NornicDB/commit/e50767a95f96db85a4536309974d0d62d243c6d6) rows without rebuilding the index, changing the query or regenerating embeddings. It measures reader effects. No claim about end-to-end database speed.

[The packer](../../../scripts/ledger-first/clauses.py) takes the exact 96-row condition including any shorter results. The original alphabetical term filter, unverified parser output and report order are unchanged. Each JSON tuple retains turn, character offset, mode, actor, action, target and literal numbers. One optional final string is the exact source slice between the original parser offsets. It can be a sentence fragment. Every input, parsed record file and read result is checked against the release manifest. The capture reads a private source file by turn and offset. No external retrieval service runs. Users' reports are the source. The reader never receives gold labels or reference answers.

Start from the complete compact pack. Rank proposed quotes by the sum of three binary indicators. One flags explicit numbers, one flags modality, negative language or a lexical cue, and one flags a missing actor, verb or target. Break ties by overlap of case-folded alphanumeric words of length three or more with the question, then source position. Insert a full quote if it fits. Count JSON escaping, newlines and the legend. The 16,000-character evidence ceiling matches the baseline. Actual token counts can differ. The question, unchanged reader instructions and output allocation are separate. No truncation of an individual quote.

The same two ordering and two update questions from each of the first two conversations per split form 32 pairs. Hybrid is first on even zero-based pairs. Qwen and Gemma process one item at a time per server. Every call uses [the earlier prompts and sampler](../../../scripts/ledger-first/reader.py), temperature zero, seed 20261217, no thinking, 1,100 reader tokens and 12 judge tokens. The judge sees one question, reference, rubric and response. The condition and evidence are hidden. It assigns zero, half or full credit. It cannot verify claims against the source independently. No official grader, paid service or model-based ingestion.

The [loaded Qwen4 35B A3B quantization and Gemma 4 26B A4B checkpoint](../model-matrix/methods.md) match the previous run. Qwen was served on the Radeon host through the existing authenticated tunnel. Its filename and build are checked per request, with a legacy serving alias. Remote weights were not rehashed. On the Mac, [Gemma](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/blob/c099eb48e663fd284577b04978a94ffccb261841/gemma-4-26B-A4B-it-UD-Q4_K_M.gguf) matched SHA-256 f2c28b3dc4776931ac6f879e11f203dec637ea0f14267a86ec8f6165f63f293f. Same llama.cpp builds b13145-efa8709c5 and b11669-620d2225c respectively. Single slots, potentially warm caches. Source records consulted on 17 December 2026.

## Analysis

[Paired scoring](../../../scripts/ledger-first/clause_results.py) counts wins, ties and losses on valid grades. Intervals use [10,000 paired draws](../../../scripts/ledger-first/summary_ledger.py) over conversations within split. Two conversations per split cannot represent the population. The compact-only comparison is historical. Repeat hybrid answers help assess run drift. The primary hybrid comparison changes both ranking and representation.

[Coverage](../../../scripts/ledger-first/clause_support.py) checks every source position and quoted span for the two question families across 100 conversations. It reproduces [the inclusion rules](../ledger-first/methods.md) before counting source hits or numeric presence. A hit establishes only that a cited message was represented. The numeric test ignores sign, units, relation to the question and whether the model selected the correct update. Report positions and offsets never count as answer numbers.

[Distance](../../../scripts/ledger-first/clause_distance.py) uses references only after inference inputs are fixed. For each missing value, find the closest parsed clause containing it in a retrieved cited turn. The reported radius is the maximum of these minimum distances. The separate packing check ignores those labels. It adds whole immediate neighbors with position and offset in source traversal order, skipping duplicates and over-budget records. No adjacent evidence entered either model.

## Reproduce

Use [the earlier environments and private input layout](../ledger-query/reproduce.md). P is the Python 3.12.16 evaluation environment. F is the original release replay directory, B the original study directory and H the hybrid directory. Use matching store digests. Rebuilding from scratch can change rows at an internal score tie. The question manifest and checksums intentionally prevent silently substituting a different run. Start with a new private work directory. Commands assume Bash from the repository root.

```bash
set -euo pipefail
umask 077
D=$PWD/scripts/ledger-first
C=$(mktemp -d)
O=$C/derived
mkdir "$O"
"$P" "$D/clauses.py" prepare "$F" "$B" "$H" "$C"
"$P" "$D/clause_support.py" "$F" "$B" "$C" "$O"
"$P" "$D/clause_distance.py" "$F" "$B" "$O"
(cd "$D" && "$P" -m unittest test_clauses test_ledger_first)
```

For local inference configure LEDGER_READER_PORT, LEDGER_READER_KEY_FILE and LEDGER_JUDGE_PORT for the two specified llama.cpp services. Use loopback only. The Gemma filename must be gemma-ledger.gguf. Local response caches are bound to model, build and request. To perform a fresh repetition always use an empty C. The recorded judge began after the reader started and graded completed answers in the same order.

```bash
"$P" "$D/clauses.py" reader "$C" "$B"
"$P" "$D/clauses.py" judge "$C" "$B"
"$P" "$D/clause_results.py" "$C" "$O"
```

The private lookups, questions, exact evidence, answers and raw grades stay in ignored scratch. The repository stores anonymous case keys, counts, grades and SHA-256 fingerprints. A public checkout alone does not include the private source caches. The archived mock and support tables suffice for offline comparison.
