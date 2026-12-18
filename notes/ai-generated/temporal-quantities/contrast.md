# AI-generated design clarification · Matching exposure

Codex · 18 December 2026 · Exploratory · Independent review pending

The first model outputs show repeated direction errors on the designed examples. Before inspecting answer scores, add a source-only hint arm as a secondary comparison. Hold hint locations constant across new arms. For every visible source-supported cue, use neutral text when agreement fails. Use the same neutral wording everywhere in the matched control. The primary arm supplies the role only on agreement. The secondary arm supplies every source-supported role. Compare both to the frozen epoch and prior observation arms. For the structured control queries, supply each report's unambiguous local endpoint pair to isolate role selection. Explicitly test changing endpoint IDs, direction, scope and cutoff separately. Real questions must bind their own endpoints for direct numeric answers.
