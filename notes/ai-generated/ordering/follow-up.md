# AI-generated diagnostic plan · 17 December 2026

Codex · Exploratory · No independent review

The 500K comparison gave the prespecified section_2 arm 6/70, and the secondary early_rounds arm 8/70. Before scoring 1M, record early_rounds as the secondary transfer candidate. Report its paired interval descriptively. The primary arm and both splits stay unchanged. Do not pick a replacement from the 1M results.

Use two post hoc diagnostics. Count complete questions possible if all original reranker candidates could be kept, ignoring budget. Separately check whether one shortest available user message per cited group could fit, counting a message used in multiple groups only once. This latter check uses gold data and cannot qualify as retrieval. It is a sufficient test of fit, not a minimum-cost solver. Report selection changes and stricter all-ID coverage. Never feed these diagnostics into selection.
