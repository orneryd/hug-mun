# AI-generated methods · Full BEAM retrieval and event comparisons

Codex · 17 December 2026 · Previously studied questions · Independent review pending

[Primary prediction](protocol.md) · [Supplementary conditions](controls.md) · [Pinned baseline and sources](../beam-full/methods.md) · [Implementation](../../../scripts/beam-m3)

## What changed

Use the same Parquet bytes, user and assistant prefixes, stop list and Snowball stemmer as the [keyword baseline](../beam-full/README.md). The original 2,000 answers and scores are frozen at a1ff735. The full protocol and supplementary contrasts were committed at 1ff2587 and 17b2691 respectively. The latter were specified during hybrid generation, before inspecting the new scores. Treat all comparisons as exploratory.

The RTX 2080 Ti served [BAAI BGE-M3](https://huggingface.co/BAAI/bge-m3) via llama.cpp CUDA, F16 GGUF, CLS pooling, 1,024 dimensions, four slots of 8,192 tokens. The running image ID matched the [earlier deployment record](../embeddings/methods.md). The mounted filename matched. The model file hash was not independently remeasured this round. The upstream conversion revision remains unknown. We used the dense endpoint. Each candidate embeds the first 2,200 user characters and 240 assistant characters separated by a space, stripped. Each question embeds its original text. No task category, source IDs, answer key or rubric enters the ranking or reader. Requests use up to 64 inputs, 16,500 total characters and three clients. Indices restore input order. We check shape, finite values, normalization, a hash of source keys and texts, and one single-input repeat per conversation. The local .npz files hold the exact arrays.

[Hug-Mun recall](../../../evidence/recall/main.go) ran with the same executable as the baseline, SHA-256 d85f311046e533f0870b662fb0013e6d3f6abe146e09efcf2e0b8d58072fb5b4. It created fresh NornicDB stores per conversation, supplied the dense vectors and collected the keyword, dense and hybrid lists. [Search dispatch](https://github.com/orneryd/NornicDB/blob/107565b9c99006d86f0f89094585d97872577d6a/pkg/search/search.go#L5315-L5332) selects dense search on empty text and reciprocal rank fusion for a nonempty stemmed query with a vector. The [defaults](https://github.com/orneryd/NornicDB/blob/107565b9c99006d86f0f89094585d97872577d6a/pkg/search/search.go#L507-L525) use equal weights and K = 60. The runner sets a zero similarity floor and limit 24. Building an approximate index in the background can change close ranks. Private artifacts include the rank lists, search logs and profiles. Other local jobs were active. No timing claims.

The [supplementary code](../../../scripts/beam-m3/arms.py) uses the same retrieval output. Event labels come from a rule-based parser applied independently of the question. A tag represents an uncertain cue. The timeline uses a single path to the beginning of each selected episode. Adjacent similarity and the eight-report maximum define the intervals. The episode boundary is an observation position. It makes no claim about the real-world time at which a fact became true. Both tests run in the application layer. No native temporal constraint, new edge type, automatic event inference model or Heimdall plugin is exercised.

## Scoring and uncertainty

The [reader](../../../scripts/beam-full/answer.py) and [judge](../../../scripts/beam-full/judge.py) retain the original prompts, limits and decoding options. The event tags count toward the same 16,000-character budget and may displace text. Rank changes can also change length. The models are sampled again even on identical prompts. Results include reader and judge variation.

[Offline replay](../../../scripts/beam-full/finish.py) loads hash-checked evaluation functions from Mohammad Tavakoli et al., [BEAM](https://github.com/mohammadtavakoli78/BEAM/tree/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation). It reconstructs each request, verifies live results and checks each workbook against the per-question scores. As in [report_results.py](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/report_results.py#L30-L67), event ordering uses normalized Kendall tau and other abilities use mean rubric credit. These are independent measurements without leaderboard certification. All external sources accessed 17 December 2026. See [baseline references](../beam-full/methods.md#inputs) for source authors, split revisions, CC BY-SA 4.0 license and checksums.

[Paired analysis](../../../scripts/beam-m3/paired.py) subtracts the earlier condition per question. It resamples whole conversations with replacement within each split, preserving each pair, for 10,000 draws with NumPy seed 20261217. Percentile intervals reflect conversation variation, conditional on this one set of model outputs. Values within 1e-10 count as ties. No multiple-testing correction. Per-task and split comparisons are descriptive.

The [source diagnostic](../../../scripts/beam-m3/audit.py) is a post hoc analysis. It runs separately after retrieval and never affects prompts or official grades. For ordering, each annotated group needs one matching cited user ID. The lower count requires every occurrence of a repeated ID, the upper accepts any. For updates we require unambiguous user IDs with distinct old and new sets. A packed source means the header of a corresponding passage reached the reader. The relevant text can still be truncated. This measures source inclusion, never proof that the answer was present.

## Reproduce

Use Python 3.12.16 and the [existing requirements](../../../scripts/beam-full/requirements.txt) with assertions enabled. For a local check with no API calls, from the repository root use the following.

```sh
s="$PWD/scripts/beam-m3"
p="$PWD/notes/ai-generated/beam-m3"
python -m unittest discover -s "$s"
python "$s/paired.py" "$p" /tmp/beam-paired-$$.csv
cmp /tmp/beam-paired-$$.csv "$p/paired.csv"
```

For the full private replay use fresh copies of the saved run directories B (baseline with sources and upstream/src) and R (this experiment), and an empty absolute output path O. Raw text, vectors, API responses, meters and profiling output are local under ignored scratch directories. Never share the raw directories as public artifacts.

```sh
mkdir -p "$O"
for arm in hybrid dense events timeline; do
  python "$s/collect.py" "$R" "$B" "$O" "$arm"
  cmp "$O/$arm/scores.csv" "$p/$arm/scores.csv"
done
python "$s/audit.py" "$B" "$R" "$O"
cmp "$O/coverage.csv" "$p/coverage.csv"
```

For a new paid experiment, set R to a new directory. Provide the pinned recall executable as EXE, the private BGE_URL embeddings endpoint and the OpenAI credential through the environment. Check prices and available budget before starting. Reuse the baseline checkout and verified data. Do not reuse a meter for a changed condition. These commands can run sequentially. The recorded study pipelined complete conversations across stages.

```sh
umask 077
f="$PWD/scripts/beam-full"
mkdir -p "$R/cache" "$R/data"
python "$s/embed_m3.py" "$B" "$R"
python "$s/hybrid.py" "$B" "$R" "$EXE"
python "$s/arms.py" "$B" "$R"
python "$f/answer.py" "$R" 16 && echo 0 > "$R/answer.status"
python "$f/judge.py" "$R" "$B/upstream" 60 && echo 0 > "$R/judge.status"
for arm in dense events timeline; do
  for step in answer judge; do
    python "$s/worker.py" "$R" "$B/upstream" "$arm" "$step" && echo 0 > "$R/$arm/$step.status"
  done
done
```

## Execution notes

The initial SSH slot launcher resolved to an unavailable Linux shell on Windows. The Git Bash launcher held the remote task slot through GPU work. A failed first archive write used NumPy's single-array writer for a named bundle. We switched to savez and reran the first conversation before any answer requests. In the completed vector build, 165,559 rows cover 163,559 user reports and 2,000 questions. The minimum cosine for the 100 single-input repeats was 0.999963. These checks cover batching stability on a sample. They cannot establish retrieval quality.

We stopped a low-priority preparation worker while serializing 1M conversation 32 and resumed at normal priority, retaining all ready conversations. A second local process prepared some large conversations ahead with the same code and separate temporary stores. The two processes happened to build 10M conversation 7 independently. All 20 keyword, 20 dense and 20 hybrid rankings, the episode records and the packed prompts matched byte for byte. Only one copy went into the live pipeline. This was a post hoc reproducibility check on one conversation. The original logs, failed attempts, exact caches and scheduling helpers remain under the private run directory.

The application meters paid calls per condition in SQLite, reserving cost before dispatch and reconciling against returned usage. It saves first nonempty capped answers. The total cost estimate combines the four new token logs with [prior full-suite usage](../beam-full/usage.json), [model comparison](../model-matrix/costs.json) and [extraction pilot](../luna-ingestion/README.md). Price references checked 17 December 2026 include [OpenAI standard and cache rates](https://developers.openai.com/api/docs/pricing) and [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini). This is research API usage before tax or billing adjustments. It excludes hardware, electricity and the cost of unrelated account activity.

## Additional depth diagnostic

After the source audit, [depth.py](../../../scripts/beam-m3/depth.py) compared the original dense top 24 with float32 dot products over every stored, unit-normalized candidate vector. Exact here means exhaustive search of the captured arrays. Ties use input order. For 24, 48, 96, 192 and 384 positions, or fewer if the history is shorter, [depth.csv](depth.csv) records strict and permissive coverage. These are candidate lists without clipping for the reader. For a conservative capacity bound, take the union of usable user positions within each annotated group, sort groups by increasing set size and greedily retain only nonempty sets disjoint from all previously retained ones. Each such group requires a distinct message. A different packing could prove a larger lower bound. Source groups can share facts and need not be a minimum evidence set.

Run `python "$s/depth.py" "$B" "$R" "$O/depth.csv"` with the private replay inputs. The keyword-to-event-label contrast in [paired.csv](paired.csv) is an additional descriptive comparison. A measured change in one category does not establish a repeatable advantage across tasks.
