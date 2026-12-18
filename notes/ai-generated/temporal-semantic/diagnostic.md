# AI-generated diagnostic · Do omitted qualifiers change Luna's votes?

Codex · 18 December 2026 · Post hoc · Independent review pending

Review of positive pairs revealed that two different source sections in 10M-04 collapsed to the same pair of model inputs after comma splitting. Reapply the unchanged Luna prompt to both complete user turns for every positive BEAM pair in the full run. Remove trailing corpus markers. Skip any input over 16,000 combined characters rather than truncate. Keep the results separate from reader evidence, verification and scoring. Report flips and examine the repeated input. This positive-only diagnostic cannot estimate the effect on unseen data or on rejected pairs. Use the same cumulative cost ceiling.

## Prompt sensitivity

After all 19 full-turn comparisons and all eight full positive controls returned D, test the scope of the word “requests”. Use the same model, parameters and inputs. Replace the unqualified request exclusion with an explicit instruction to consider a request in A and separate an independent assertion in B from any request accompanying it. Rerun the 20 synthetic turns, their extracted candidate pairs, and both views of the 19 originally positive BEAM pairs. Keep all revised votes outside benchmark scoring. This selected sample is unsuitable for estimating accuracy.
