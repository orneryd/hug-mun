# AI-generated methods · Keyword filtering and feedback

Codex · 17 December 2026 · Exploratory · Independent review pending

## Sources and data

[Tavakoli et al., Beyond a Million Tokens, §2.4](https://arxiv.org/html/2510.27246v1#S2.SS4) and [BEAM data](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data), accessed 17 December 2026. Adapted numeric data retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Earlier methods](../ordering/methods.md) identify the Parquet hashes, model revisions, user-only role filter and ID ambiguity handling. The word exclusions come from [Michaël Roynard’s keyword routine](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py). The comparisons and interpretations here are independent.

We inspected query wording before locking the [plan](protocol.md). Both splits were already examined. Input checks reconstructed all 140 original keyword queries. The baseline lowercases word tokens, excludes stop words, drops tokens shorter than three characters and applies SQLite FTS5 Porter normalization. Restoring every word retains normalization. Removing formatting uses the trailing count patterns in [questions.py](../../../scripts/query/questions.py). Focus excludes normalized terms occurring in at least 14 of the 70 stripped queries in that split. This uses the benchmark’s query distribution and would require a separately fitted vocabulary for deployment.

## Search and scoring

The [paired Go harness](../../../scripts/events/build.sh) used the same [NornicDB revision](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda) as before. Each split used two identical, freshly indexed temporary stores of full normalized user messages. The first index supplied the scores. Query order rotated by question. All 1,120 keyword lists matched the second index exactly. All 140 baseline lists matched the prior global keyword ordering. The repeat checks are separate from the three-channel budget. The retrieval runs were CPU-profiled on macOS arm64, Go 1.27.4, GOMAXPROCS=3. No warm-up queries, uncontrolled OS cache and concurrent runs. No latency claims.

We retained the [previous global hybrid and vector lists](../scoped/methods.md). Feedback uses the top five vector results within the same conversation. Candidate terms must occur in at least two messages. Rank terms by supporting message count times log((1 + conversation size) / (1 + document frequency)), breaking ties alphabetically. Exclude original terms, stop words, common query terms and terms shorter than three characters. Append up to five terms. This uses no additional search call, but vector results must be ready before the keyword call.

For each strategy, merge the three top-40 lists in hybrid, keyword, vector order by rank and deduplicate. The minimum distinct count per question across all eight strategies sets a joint cap. Earlier experiments had different caps. We used cached logits for identical original question and passage pairs and the pinned CPU MS MARCO reranker for 1,210 additional pairs on 500K and 1,358 on 1M. [Evaluation](../../../scripts/query/evaluate.py) constructs every selection before loading references. The original question and returned user text remain unchanged.

The primary paired comparison uses 20,000 conversation-level resamples, seed 20261217. Sign tests exclude tied conversations. The other variants are exploratory. Wins and losses compare against the baseline except for focused feedback, where the comparator is focus alone. The 1M unique-ID view excludes four entire conversations. Strict and permissive views instead require all possible occurrences of a matched ID or allow any occurrence.

[Recovery](recovery.csv) traces the prior missing groups in both splits, excluding ambiguous IDs. Counts of overlapping terms are per group and can overlap across categories. Bit values 1, 2, 4, 8 and 16 in the frozen flags identify original matches, short non-stop terms, longer stop words, short stop words and feedback terms. Group hits use any cited alternative. The separately recorded top-level source count is a mechanical property of source_chat_ids. [annotations.py](../../../scripts/query/annotations.py) compares that count with the question, ordering_tested, rubric and other fields without altering the labels.

## Reproduction

Run `python3 scripts/query/replay.py` from the repository or extracted package root using Python 3.10+. This verifies hashes, runs the earlier studies and tests, and recomputes four tables from frozen keyword lists, flags and reranker order. The [annotation table](annotations.csv) is frozen. To recheck it separately with pyarrow, run `python3 scripts/query/annotations.py 500K.parquet 1M.parquet "$empty_directory"` and compare the resulting CSV.

A fresh search needs the private earlier input directories under a common lab root, the sorted stop-word JSON, and the same model files. The stop-list SHA-256 is `16d08e04076a0fbb2eee588452e6618d5526da72a5161d0145e2ea8ff88bc400`. Use a separate checkout and empty work directory per split to preserve frozen results. The relative names below follow the earlier local runs.

```sh
sh scripts/events/build.sh "$binary"
python3 scripts/query/questions.py "$work" "$lab/ordering/$split" "$lab/events/$split" "$lab/ordering/stop.json"
(cd "$work" && GOMAXPROCS=3 nice -n 5 "$binary" <request.json >search.log 2>&1)
"$onnx_python" scripts/query/freeze_query.py "$work" "$lab" "$out/$split.json"
```

The work directory basename must be 500K or 1M. No original conversation, answer, private path or model weights are included in the numeric replay.
