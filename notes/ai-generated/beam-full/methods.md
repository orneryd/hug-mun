# AI-generated methods · BEAM answer quality

Codex · 17 December 2026 · Single exploratory run · Independent review pending

[Result](README.md) · [Plan before scoring](protocol.md) · [Code](../../../scripts/beam-full) · [Prior source-selection study](../update-choice/README.md)

## Inputs

All links accessed 17 December 2026. Mohammad Tavakoli et al., [Beyond a Million Tokens](https://arxiv.org/abs/2510.27246), BEAM tasks and evaluation. All conversations in Mohammadta's [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) (100K, 500K, 1M) and [BEAM-10M](https://huggingface.co/datasets/Mohammadta/BEAM-10M/tree/9b2096193fe74e2837e4713e483351e19817773c/data) (two shards), CC BY-SA 4.0. Original file hashes are checked by [prepare.py](../../../scripts/beam-full/prepare.py), [run.py](../../../scripts/update-choice/run.py) and [ten.py](../../../scripts/update-choice/ten.py). Local conversation numbers repeat across splits. The full key includes split, conversation, category and question.

## What the reader saw

[Hug-Mun recall](../../../evidence/recall/main.go), revision ea767aa0d26799bb583a749842e563686e2f8b7b, built inside [NornicDB 107565b9](https://github.com/orneryd/NornicDB/tree/107565b9c99006d86f0f89094585d97872577d6a) on Apple silicon, Go 1.27.4. Each conversation starts with fresh storage. Search runs after index construction, with reuse within the conversation. No embedding model, plugin, inference at ingestion, event graph or temporal ledger. Full histories are searchable through clipped turn representations. Every user turn forms one candidate with the immediately following assistant reply if present. Index English Snowball stems of the first 2,200 and 240 characters respectively. Search stemmed question text with db.Search, up to 24 hits. Pack the first 800 and 270 characters of each hit within 16,000 characters in rank order, then display retained excerpts in turn order with time anchors when present. Ranking IDs in [scores.csv](scores.csv) are candidates before packing.

[Answer prompt and payload](../../../scripts/beam-full/answer.py) use the question and excerpts. No categories, annotated update cutoffs, gold IDs, reference events or rubrics enter the reader. Luna uses the standard Responses tier, reasoning off, default sampling and no fixed seed. The first worker stopped when a response reached 1,100 output tokens. On resumption we preserved every nonempty first response, including 14 capped answers. No replacement, exclusion or extra answer attempt. Raw local artifacts include the original failure. Prompt hashes cover the complete serialized API payload.

## Scoring

Pinned [BEAM source](https://github.com/mohammadtavakoli78/BEAM/tree/b2da22eac88bb0874c64665f13457eb99835774a/src) by mohammadtavakoli78. The adapter checks five file hashes and loads the upstream [metric functions](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/compute_metrics.py) and unified prompt. GPT-4.1 mini uses Chat Completions at temperature 0 with limits of 640 tokens per rubric and 32 per event pair. The custom transport meters calls and saves responses. Offline [replay](../../../scripts/beam-full/finish.py) runs the upstream [get_rubric and run_evaluation](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/run_evaluation.py) bodies, bypassing unused model initialization and console output. It checks request hashes, answers, all grader outputs and the ten means in each unmodified [report_results.py](https://github.com/mohammadtavakoli78/BEAM/blob/b2da22eac88bb0874c64665f13457eb99835774a/src/evaluation/report_results.py#L30-L67) workbook.

Event ordering uses normalized Kendall tau-b after model matching, including tied bottom ranks for missing entries. The workbook uses neither F1 nor the product of F1 and tau. Other tasks average rubric scores. Our additional pooled mean weights each question equally. Full credit means the reported metric equals one. The descriptive 95% interval uses 10,000 resamples of whole conversations within splits, seed 20261217. This measures variation across conversations, excluding model and judge rerun variability. [Usage](usage.json) applies [OpenAI pricing](https://developers.openai.com/api/docs/pricing) and [GPT-4.1 mini rates](https://developers.openai.com/api/docs/models/gpt-4.1-mini) to recorded tokens. USD estimates exclude tax and account adjustments.

## Reproduction

From the Hug-Mun root, use Python 3.12.16 with [pinned packages](../../../scripts/beam-full/requirements.txt). Run with assertions enabled. The first two checks need no API key or private data.

```sh
f="$PWD/scripts/beam-full"
p="$PWD/notes/ai-generated/beam-full"
python -m unittest discover -s "$f"
python "$f/summary.py" "$p/scores.csv" | diff - "$p/summary.json"
```

For local offline replay, set R to a fresh private copy of the saved run containing data, meter.sqlite and upstream/src. Use an absolute path. The native workbooks include creation timestamps. Compare their numeric cells and the per-question records.

```sh
python "$f/finish.py" "$R" "$R/upstream" "$R/replayed"
cmp "$R/replayed/scores.csv" "$p/scores.csv"
```

For a **new paid run**, use an empty absolute R, the pinned BEAM checkout at U and the pinned NornicDB checkout at N. Put the verified Parquet files under D using 100K/data.parquet, 500K/data.parquet, 1M/data.parquet and original shard names under 10M/. Configure OPENAI_API_KEY privately. Check prices before reuse. Both workers must share the same meter. The run cap is USD 15 per fresh R. New live outputs can vary.

```sh
umask 077
mkdir -p "$R/data"
runner="$PWD/evidence/recall/main.go"
(cd "$N" && GOWORK=off GOMAXPROCS=3 go build -mod=readonly -tags noui,nolocalllm -o "$R/recall" "$runner")
python "$f/prepare.py" "$D/100K/data.parquet" "$D" "$D/10M" "$R/recall" "$R/data"
python "$f/answer.py" "$R" 16
python "$f/judge.py" "$R" "$U" 60
python "$f/finish.py" "$R" "$U" "$R/export"
python "$f/summary.py" "$R/export/scores.csv" > "$R/export/summary.json"
```
