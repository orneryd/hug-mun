# AI-generated methods · Comparing dense embeddings

Codex · 17 December 2026 · Previously examined BEAM conversations · Independent review pending

## Data and scope

We used the [BEAM event-order questions](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) from Mohammad Tavakoli et al., [Beyond a Million Tokens, §§2.4 and 4](https://arxiv.org/html/2510.27246v1). The authors used BGE-small-en-v1.5 for dense retrieval with FAISS. This independent Hug-Mun comparison uses NornicDB and measures coverage of source groups. It cannot establish event correctness, order or an official BEAM score. Data and tables derived from BEAM retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Sources accessed 17 December 2026.

[Extraction and revisions](../ordering/methods.md) identify the original Parquet checksums, MiniLM and reranker versions, and Michaël Roynard’s stop list. Both Parquet hashes were rechecked. There were 19,029 user messages on 500K and 37,315 on 1M. Each split has 35 conversations with two questions each. We searched only the question’s own conversation. No answers, reference IDs or grades were supplied to the retriever. Original text and embeddings stay local.

## Conditions

- **mini** reuses the original normalized 384-dimensional [MiniLM vectors](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) for both documents and questions. We matched each message by key, text and scope, and checked every question in order against the original text. The earlier encoder used attention-masked mean pooling with a 256-token cap including special tokens.
- **small** uses [BAAI BGE-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) with CLS pooling and L2 normalization, 384 dimensions. ONNX SHA-256 `828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35`. The tokenizer accepted every shared prefix within 256 tokens. All arms used the original question without a retrieval prompt. The [model card](https://huggingface.co/BAAI/bge-small-en-v1.5#usage) also suggests a query instruction for retrieval. That variation was not tested.
- **m3** uses the dense output of the running [BAAI BGE-M3](https://huggingface.co/BAAI/bge-m3) service on an NVIDIA GeForce RTX 2080 Ti. It ran llama.cpp CUDA, F16 GGUF, CLS pooling, 1,024 dimensions, 8,192 context per slot. GGUF SHA-256 `daec91ffb5dd0c27411bd71f29932917c49cf529a641d0168496c3a501e3062c`. Image ID `sha256:0eee1b477a28c1bd8806885d50447caa302eef5c977846f1177330def5fcd185`. Upstream conversion revision unknown. This compares deployed pipelines. Tokenizers, precision, hardware and pooling differ. Sparse and multi-vector M3 retrieval were outside scope.
- **full** uses the same M3 service on uncut text. The primary comparison shares the exact source prefix ending at MiniLM’s last retained content token. Retokenizing every truncated prefix preserved the original MiniLM token IDs. Only 807 and 968 messages required another call at full length. No question was truncated. All unchanged M3 vectors were reused, including every question.

We issued 58,259 embedding inputs to the RTX in batches of up to 64 with three concurrent requests and no transport retries. Each response was restored to input order using the returned indices. Checks covered shape, finite values, unit norm and row identity. In 28 additional single-input checks the lowest cosine against a batched vector was 0.999952. Floating-point and batching effects may change close ranks. The local dataset manifest identifies the exact arrays used.

## Retrieval and analysis

We built [Hug-Mun recall](../../../evidence/recall/main.go) from local revision `5721dbcc7c55a93ce7bf383ddb802a56198d12c8` with [NornicDB a9ac4314e](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda). The Go evidence tree matched that revision. The worktree contained new experiment files. Go 1.27.4, macOS arm64, Apple M2 Max, GOMAXPROCS=4, Python 3.12.16, ONNX Runtime 1.24.4, tokenizers 0.22.2 and NumPy 2.4.4. Database searches ran with CPU profiles, concurrent workloads and uncontrolled OS cache. No timing comparison.

[Search](../../../scripts/embeddings/search.py) built isolated temporary indexes for every condition. We retrieved 40 dense hits, 40 Porter-normalized hybrid hits and 40 normalized keyword hits. Focused feedback replaces only the keyword list, using the model’s own first five dense results and the [prior rules](../query/methods.md). The common vocabulary uses all questions within each split. This is exploratory and would require independent fitting for deployment. We rechecked all 560 MiniLM channel lists against the earlier study.

[Ranking](../../../scripts/embeddings/rank.py) interleaves hybrid, keyword and dense hits by rank, retaining the first occurrence. We capped every method at the smallest of eight distinct pools for each question. A shared [MS MARCO cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a) scores original question and message text with the prior 256-token setup. We reused cached scores for identical pairs and scored unseen pairs once. Equal scores sort by message key.

[Scoring](../../../scripts/embeddings/compare.py) builds choices before opening the references. Ranked contexts take reranked messages in order. Packed contexts alternate section openings and reranked messages, then use chronology to fill space. Each unique message costs its character count plus two. A whole message must fit. The predeclared outcome uses focused feedback and packing. A group needs one of its listed sources. A complete question needs every group. Cited groups and requested events can differ in count. The 1M main result excludes four conversations with reused IDs. Lower and upper sensitivity rows instead include all questions and require all or any occurrences of an ambiguous ID.

Paired percentage-point intervals use 20,000 whole-conversation bootstrap draws, seed 20261217. Sign tests count non-tied conversations by direction. Secondary comparisons have no multiplicity adjustment. The [additional index check](diagnostic.md) used [float64 exhaustive cosine](../../../scripts/embeddings/exact.py). Its CSV includes all questions, with strict scoring for the flagged ambiguous rows.

## Reproduction

Run `python3 scripts/embeddings/replay.py` from the repository or extracted replay package using Python 3.10+. It verifies digests, replays earlier studies, checks frozen index comparisons, and rebuilds the question and summary tables. It requires no network, model weights or raw messages. It does not regenerate embeddings, indexes or cross-encoder scores.

A live rerun requires the lab inputs described in the [prior methods](../query/methods.md), including the scoped requests, earlier score caches and the model files. Use a fresh lab work directory per run. Keep the same split directory names. The commands below assume an empty study output location in a disposable copy for the new JSON and CSV files. Preserve the original recorded results. The M3 endpoint must accept OpenAI-format embeddings. The earlier scoped request supplies MiniLM vectors.

```sh
export GOWORK=off GOMAXPROCS=4
sc="$repo/scripts/embeddings"
work="$lab/embeddings"
mkdir "$work"
(cd "$repo/evidence" && go build -tags noui,nolocalllm -mod=readonly -o "$work/recall" ./recall)
cd "$work"
# Supply small/model.onnx and small/tokenizer.json at the pinned revision.
# Set BGE_URL to the authorized embedding endpoint including /v1/embeddings.
"$py" "$sc/encode.py" m3
"$py" "$sc/encode.py" small
for s in 500K 1M; do
  "$py" "$sc/audit.py" "$s"
  for m in mini m3 full small; do "$py" "$sc/search.py" "$s" "$m"; done
  "$py" "$sc/rank.py" "$s"
done
"$py" "$sc/exact.py"
"$py" "$sc/compare.py" "$repo/notes/ai-generated/embeddings"
"$py" "$sc/export.py" "$destination/dataset"
```
