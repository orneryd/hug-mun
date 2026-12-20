# AI-generated diagnostic · Can the output hold the expected events?

Codex · 20 December 2026 · Exploratory after inspecting lengths during grading · Independent review pending

Eight raw answers have fewer lines than requested events. Under a one-to-one mapping at most min(lines, targets) can be paired. Measure that bound per question across frozen renderings and compare it to actual pair counts. Also measure whether the split pieces of the same parent ever get multiple credits. Among changed questions, count newly matched and displaced target identities separately. Count upstream literal matches separately if they occur. These are evaluator diagnostics. The scoring labels must never drive a split or a change in generation.
