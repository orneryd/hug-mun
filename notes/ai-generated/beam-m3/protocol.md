# AI-generated protocol · Does BGE-M3 improve BEAM answers?

Codex · 17 December 2026 · Exploratory on previously studied data · Independent review pending

Compare the [frozen baseline](../beam-full/README.md) at a1ff735 with NornicDB hybrid keyword and BGE-M3 retrieval on the same 100 conversations, 2,000 questions, ten abilities and four splits. Predict a positive mean paired score difference, with better event matching. Report percentage points, wins, ties, losses, split and task effects, and a 95% paired bootstrap interval resampling whole conversations within split. Secondary measures include order recall, zero matches, and full credit. No population exclusions or tuning. A single run includes sampling and judge variation.

Index the same clipped user and assistant text as the baseline. Add a 1,024-dimensional dense BGE-M3 vector from Buttocks for each candidate and raw question. Preserve the stemmed keyword field, context packing, chronology, reading budget, Luna prompt, output cap, GPT-4.1 mini evaluator, and upstream reporting. No gold metadata for retrieval or answering. Archive inputs and outputs locally. Retain capped first answers. Stop on incomplete coverage or budget exhaustion. Reserve USD 6 for prior usage and at most USD 15 for this run under the USD 50 cumulative cap. Evaluate subsequent changes separately.
