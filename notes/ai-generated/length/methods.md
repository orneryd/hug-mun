# AI-generated methods · Equal-length keyword controls

Codex · 17 December 2026 · Exploratory · Independent review pending

## Sources

[BEAM by Tavakoli et al.](https://arxiv.org/abs/2510.27246), [pinned data revision](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data), accessed 17 December 2026. Numeric derivatives retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [original study](../ordering/methods.md) documents the source checksums, scoring rules, model revisions and stop list from [Michaël Roynard’s keyword function](https://github.com/dutiona/papers-material/blob/ffa81056b0c52b2d46943da0326ee49d519fdc93/src/routing/router.py). The [section study](../scoped/methods.md) supplied the common whole-conversation hybrid and vector lists. The [event study](../events/methods.md) supplied the two earlier keyword lists, term lengths and [experimental harness](../../../scripts/events/build.sh) on [NornicDB a9ac4314e](https://github.com/orneryd/NornicDB/commit/a9ac4314e0828a4546cfb6e12e0f52c5173e8bda). These are independent Hug-Mun measurements.

## What was matched

[controls.py](../../../scripts/length/controls.py) uses the prior event term count for each message. All controls use 451,586 normalized terms across 19,029 messages on 500K and 724,599 across 37,315 messages on 1M. The prefix takes the first k terms, and random controls sample positions without replacement using the [fixed seeds](protocol.md). The earlier parser still supplies k. This is a selection test and cannot establish how a parser-free system would perform.

Term counts match exactly. The event method extracts source spans before Porter normalization while the controls select after normalization. In 824 and 1,291 messages respectively, the normalized event sequence was not an exact subsequence of the original normalized terms. For example, splitting contractions can change tokens. Both messages discussed in the findings passed the subsequence check.

We used fresh conversation-scoped keyword indexes for the four new variants, 70 queries each per split. The earlier lists were frozen. Each strategy has three top-40 channels. We interleave hybrid, keyword and vector by rank, deduplicate and cap all six arms at the smallest unique count per question. This differs from the two-way cap in the earlier run. We reused prior scores for identical pairs. The same CPU MS MARCO model scored 1,177 and 1,375 additional pairs. All reader text and ranking inputs were original messages.

[compare.py](../../../scripts/length/compare.py) selects messages before opening source groups. Rows report group coverage, complete sets and all cited IDs. The four longer conversations with repeated IDs appear only in strict and permissive sensitivity views. We used 20,000 paired resamples of whole conversations with seed 20261217. The exact sign test drops tied conversations. A zero-width interval from no discordant questions does not establish equivalence. Random seeds are sensitivity checks on the same questions. No multiple-testing or generalization claim is made.

[lexical.py](../../../scripts/length/lexical.py) checks exact intersection of the supplied normalized terms against the full source message. A shared word can be uninformative. The union of all measured lists is a diagnostic, not a deployable result. Even allowing any message sharing a term plus the two fixed channels, 21/70 and 7/62 questions would have complete evidence. These figures describe that hypothetical rule only.

## Verification

An independent pass reconstructed the four controls from source positions and checked keys, scopes, query equality, character charges, selected counts and coverage for all 8,160 result rows. The two split runs used isolated synchronous temporary stores on macOS arm64, Go 1.27.4, GOMAXPROCS=3, Python 3.14.7 for sampling, Python 3.12 for ONNX scoring and CPU profiling during retrieval. There were no warm-up queries. OS cache and other workloads were uncontrolled. No throughput or latency conclusions are drawn.

The first reranker launch stopped before scoring on a relative input path. Resolving the directory and retrying reused the completed unmodified search results. Run `python3 scripts/length/replay.py` with Python 3.10+ to check hashes and reproduce the four tables from frozen rankings and term-overlap positions without downloading models. This does not rebuild the database or perform inference.

For fresh retrieval, use a separate checkout and authorized local inputs from the prior studies. Use absolute paths for the binary, work and output directories, with the work directory named 500K or 1M under a sibling directory of scoped and events. The event run directory contains request.json and scores.json. The original split directory contains the previous input, section and logit files.

```sh
sh scripts/events/build.sh "$binary"
python3 scripts/length/controls.py "$event/request.json" "$work"
for pair in prefix random2; do
  (cd "$work/$pair" && GOMAXPROCS=3 nice -n 5 "$binary" <request.json >search.log 2>&1)
done
"$onnx_python" scripts/length/freeze_length.py "$work" "$original" "$model" "$out/$split.json"
python3 scripts/length/lexical.py freeze "$original" "$event" "$out/$split-overlap.json"
```

Use the new numeric inputs in a new study copy of the comparison and diagnostic scripts. Preserve the prior frozen records. The package omits private working files, model weights and original conversations.
