# AI-generated follow-up · Reserve a place for every source

Codex · 20 December 2026 · Exploratory after seeing the main outcomes · Independent review pending

The 24-message shortlist lost 53 complete sets. Can we retain every turn in the original compact view while allocating space unevenly? Jing Yu, Yibo Zhao, Jiaming Zhang and Xiang Li, [LazyMem v2, p. 1](https://arxiv.org/pdf/2607.22690v2#page=1), accessed 20 December 2026, motivate broad retrieval and selective construction. Their trained system uses overlapping windows. We test deterministic text windows and no training. The paper supplies no estimate for BEAM.

Use the same routed prompts, both searches, same two rubrics, 16,000-character cap and unchanged fictional report policies. Keep one excerpt per originally represented report. Allocate equal shares as a control with a second round to spend unused space. Then double the weight of the first quarter by prior retrieval rank. Separately rerank assertions by query overlap and support in neighboring retrieved messages within two report positions, using the same weighted allocation. No new reader. Lock pointers before scoring. One sweep. Predict more than 280 two-stem groups and 385 correctly supported pairs while preserving all 57 complete sets in the date-preserving view. Report regressions and per-question uncertainty.
