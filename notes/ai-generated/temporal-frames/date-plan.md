# AI-generated extension · Preserve date precision

Codex · 18 December 2026 · Added during statement extraction before observing retrieval outcomes · Independent review pending

The existing dated pool has 1,008 direct month/day mentions, 287 full direct dates and 35 records with a date from outside the assertion. The direct month/day mentions yield 314 distinct strings. No simple relative day or week expressions with later, before or after were detected here.

Have local Qwen reformat each distinct direct sparse date in isolation. Validate every component against a separate calendar parser and the source span. Count agreement, refused or invalid proposals, and invented years. Compare accepted dates with deterministic normalization. Preserve missing components, including year, rather than supplying today's date or a nearby year's value. Retain the original string. The normalizer must not independently decide which event a date modifies.

In a separate view canonicalize model-selected dates on both sides only when the selected span identifies the literal date correctly. Require the same confirmed full dates for elapsed-time calculations. Compare with the strict arm. Add synthetic sparse, invalid, ambiguous and relative expressions. For day or week offsets require a unique earlier stated full date attached to a specifically linked event in the same scope. Label computed dates inferred and bar their use as stated. This is an authored test of the offset rule only. Keep the original scores separate.
