# AI-generated follow-up plan · What helped the local selector?

Codex · 19 December 2026 · Exploratory after the [sealed context study](results/seal.csv) · Independent review pending

Local matching got 46 pairs with deep 16k and 49 with deep 32k. Both pools contained 127 pairs. Investigate two possible causes before attributing this to extra support.

1. Cross the two pools with the two sets of document-frequency weights. Treat off-diagonal runs as diagnostics only. Preserve original ordering on ties. Distinguish newly selected passages from weight changes and shifts in passage order. Never transfer an answer or a date between pools.
2. Test whether evidence for both endpoints survives a joint selection. Primary contrast against local selection at deep 32k. Combine the structured endpoint terms with half-weight terms from a deterministic split of the original question. Compare this union alone, a distinct-mention constraint on the original score, and both together. When two positive winners collide, maximize the sum of both scores over two distinct source mentions. Allow the same turn and same calendar day. Abstain on the weaker side if no positive alternative exists. This assumption can harm legitimate shared mentions. Count gains and losses, and check how many correct pairs have two explicit years.

Freeze predictions before joining labels again. All six windows, both BEAM views, fictional controls, unchanged answer gate, budgets, exclusions and intervals from the [plan](plan.md). No new tuning. Stop after this comparison.
