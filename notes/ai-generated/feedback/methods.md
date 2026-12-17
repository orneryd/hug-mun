# AI-generated methods · Feedback transfer

Codex · 17 December 2026 · Reanalysis of frozen searches with new reranker evaluations · Independent review pending

## Sources

This extends local Hug-Mun commit `290ee0d3064eb929643c8a0e276bce359bd5f87d`. The [embedding study](../embeddings/methods.md) identifies the NornicDB revision, RTX BGE-M3 artifact, BGE-small, MiniLM, MS MARCO and their settings. The [keyword study](../query/methods.md) records the filtering rules and attribution to [Michaël Roynard’s keyword routine](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py). This is an independent Hug-Mun analysis.

[BEAM 500K and 1M data](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) by Mohammad Tavakoli et al. and [Beyond a Million Tokens §2.4](https://arxiv.org/html/2510.27246v1) are the source benchmark. See [extraction and hashes](../ordering/methods.md). The adapted numeric tables and ranks retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Sources recorded 17 December 2026. Evidence coverage cannot substitute for sequence evaluation.

## Procedure

[Freeze](../../../scripts/feedback/freeze_transfer.py) rebuilt the focused keyword requests from each provider’s five highest vector hits. On all 560 lists it checked the request, conversation and keyword result positions against the previous run. It used the original user messages, questions and stop list. The vocabulary includes frequencies from the evaluated query set. All splits have been studied before. No evaluation labels informed the new ranking.

[Selection](../../../scripts/feedback/transfer.py) takes hybrid and dense hits from the main encoder and the focused keyword list from the feedback provider. It interleaves hybrid, keywords and dense in that order by rank, skipping duplicates. The matched count is the minimum across the earlier cap and all 32 distinct-list sizes per question. The sensitivity check uses its own six-list comparison. Ties in reranker logits sort by message key. We alternate ranked messages and section openings, then fill in transcript order, charging two separator characters per message and up to 20,000 characters total.

The search counts are modeled using prefixes of previously recorded NornicDB lists. We made no new database or embedding calls. A mixed search with 35 main dense hits requests 40 hybrid, 40 keyword, 35 dense and five provider hits. Same-provider feedback reuses the first five dense hits, so the 35-hit control uses 115 slots and the 40-hit control uses 120. Matched candidate counts are equal. Latency, a live short-depth index request and the cost of multiple embedding spaces remain untested.

The main analysis reused 7,850 and 8,496 previously scored question-message pairs, then scored 69 and 100 additional pairs. The separate sensitivity run started from the same prior cache and scored 33 and 37 additional pairs, which may overlap the main run. Fresh pairs used the earlier 256-token CPU ONNX reranker with three intra-op threads on Apple M2 Max, Python 3.12.16, ONNX Runtime 1.24.4, tokenizers 0.22.2 and NumPy 2.4.4. We checked the reranker and tokenizer hashes. A script import error during setup was corrected before the completed runs. All 140 questions were processed.

[Evaluation](../../../scripts/feedback/evaluate_transfer.py) constructs all selections before loading references. We use [the earlier scoring functions](../../../scripts/ordering/score.py). Each group needs one cited source. The eight questions in four longer conversations with repeated IDs are omitted from the primary 1M view. Lower and upper rows require every occurrence or any occurrence of a matched ID. Intervals use 20,000 whole-conversation resamples, seed 20261217. Two-sided exact sign tests use non-tied conversation differences. Intervals including zero and very few changed conversations leave direction uncertain. No multiplicity adjustment was applied.

## Reading and replaying the data

In the CSV files, model supplies hybrid hits, dense supplies vector hits and donor supplies feedback terms. Codes mini, small, m3 and full mean MiniLM, BGE-small, BGE-M3 prefix and BGE-M3 full input. Matched, ranked and packed count complete questions at each stage. The corresponding hits columns count individual groups. Prior is the earlier main model’s self-feedback result. Own compares to the same main model and depth with its own feedback. Standard compares to its 40-hit control. Deltas use own. All totals are per condition. Do not add the overlapping ID views.

Run `python3 scripts/feedback/replay.py` from the repository or extracted package with Python 3.10+. It checks the previous studies, historical controls, tests and four recomputed tables without raw text or models. To regenerate ranks in a separate copy with empty output filenames and the [previous private lab inputs](../embeddings/methods.md), use the pinned model environment.

```sh
"$py" scripts/feedback/freeze_transfer.py "$lab"
"$py" scripts/feedback/freeze_transfer.py "$lab" --sensitivity
python3 scripts/feedback/evaluate_transfer.py "$empty_results_directory"
```
