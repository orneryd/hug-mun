# AI-generated methods · Searching inside sections

Codex · 17 December 2026 · Local exploratory comparison · Independent review pending

## What changed

We used the [BEAM event-order questions](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data) by [Tavakoli et al.](https://arxiv.org/abs/2510.27246), accessed 17 December 2026. Dialogue and reference answers are omitted. Derived numeric inputs and tables retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See the [preceding study](../ordering/methods.md) for Parquet hashes, role and ID rules, embedding and reranker revisions and attribution to [Michaël Roynard’s keyword routine](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py). This independent Hug-Mun study uses its own evaluation.

A fresh run of [recall](../../../evidence/recall/main.go) (functions compare and run) used [NornicDB a9ac4314e](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda). It indexed 19,029 and 37,315 user messages respectively. Each had a conversation label and a section label. Both searches shared each index. Search labels do not provide authorization. No database source change was required.

For each question we used the same query embedding and terms. Each search used cosine vector retrieval on the original corpus plus keyword and hybrid retrieval on the Porter-normalized corpus. We alternated which strategy ran first per question within each index. All ten local searches use the same question. We rotated the first section during merging, independently of which sections contained the evidence.

- **Union** counts distinct messages across the three channels, before matching. There are 120 requested slots on both sides. Fewer may return.
- **Matched** interleaves hybrid, keyword and vector by rank and discards duplicate IDs. Local results are then interleaved across sections. Both sides stop at the smaller distinct count for that question. This is the primary comparison. Whole-list coverage is independent of the reranker order.
- **Ranked only** takes whole messages in descending cross-encoder order. **Early ranked** alternates the start of the conversation with ranked messages. **Early rounds** alternates the start of each section with ranked messages using the [previous selector](../../../scripts/ordering/select_timeline.py). Those last two can recover messages outside the candidate list. Packing charges Unicode characters plus two per distinct message. It skips oversized messages and returns selected positions in source order.
- In the [post hoc check](diagnostic.md), either list can supply a group. This increases available evidence and is excluded from the matched comparison.

## Verification and uncertainty

Each frozen record contains eleven scopes in conversation-first order, three lists per scope in hybrid, keyword and vector order, summed search nanoseconds per scope, a cache count and a common ranking of the matched messages. The ranking uses cached scores for previously scored pairs and the same CPU ONNX model for new pairs. The question, message text and scope were checked against the previous files. Ties use the message key. The scorer opens the reference groups only after selection. The separate raw-file audit reconstructed selections from string keys and checked counts, character charges, groups, completeness and every-ID coverage.

The sampling unit is the conversation, with two questions kept together. Paired intervals use 20,000 bootstrap draws and seed 20261217. The sign test drops tied conversations. With no informative pairs, the reported 1.0 and a zero-width resampled interval cannot show equivalence. The 1M sensitivity views count every possible position or any possible position for a repeated ID. They bound each arm separately.

## Reproduction

Run `python3 scripts/scoped/replay.py` with Python 3.10+ from the repository or extracted package root. It checks hashes, runs both test sets and recomputes five CSVs from channel hits and reranker order. It does not run the models or rebuild the indexes. [Optional source verification](../ordering/methods.md) requires pyarrow and the two original data files.

For a new retrieval run, use the private pre-encoded inputs, previous split files and model directory. The shell variables below refer to local paths. Run separately per split with a fresh absolute output directory. See [prepare.py](../../../scripts/scoped/prepare.py) and [freeze.py](../../../scripts/scoped/freeze.py) for input fields.

```sh
mkdir "$out"
(cd evidence && GOWORK=off go build -mod=readonly -tags noui,nolocalllm -o "$out/recall" ./recall)
python3 scripts/scoped/prepare.py "$encoded" "$previous" >"$out/request.json"
(cd "$out" && GOMAXPROCS=3 nice -n 7 ./recall <request.json >search.log 2>&1)
python3 scripts/scoped/freeze.py "$out" "$previous" "$cross" "$out/frozen.json"
```

The retrieval run used Go 1.27.4 on macOS arm64. The temporary stores had synchronous writes, a newly built index per text representation and no dedicated warm-up queries. We enabled CPU profiling. The host had other active tests and an uncontrolled OS cache. Times are one observation per question, summed across serial search calls including options setup. They exclude ingestion, indexing, encoding, reranking and generation. They cannot establish production latency. A later test exposed that linked replies could cross sections. We restricted parent and reply to the same section in Hug-Mun. The experiment had no reply edges, so the added check never executes on the tested inputs.

[Input digests](inputs.sha256) identify the local encoded corpora, previous logits and ONNX files. The [study manifest](SHA256SUMS) covers the frozen inputs, code, plans and computed tables.

## Historical drift

The old and fresh global unions shared 4,971 of 4,978 historical positions on 500K and 4,989 of 5,000 on 1M, counting question and message pairs. The fresh runs returned 4,977 and 5,001. The complete memberships matched for 60/70 and 54/70 questions. All 140 vector lists retained their exact order. Hybrid and keyword lists varied. The new run added section labels, rebuilt both indexes and changed the query schedule. The comparison does not isolate the reason for the variation. Only within-run comparisons are used for the paired results.
