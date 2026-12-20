# AI-generated follow-up · Can one assertion surface a message?

Codex · 20 December 2026 · Exploratory on development data · Independent review pending

After the first audit we expanded excerpts for scoring only. Of 175 missing strict matches, 126 required other messages under both layouts. Can lexical ranking over assertions retain matches that whole-message ranking misses?

Keep the original question, the earlier draft as a vocabulary source when available, BGE-M3, top 24 seeds, chain bonus, 192 messages and 16,000 characters of evidence per pass. Compare adding draft words to message ranking against using the strongest individual assertion for lexical ranking with those same words. Both use the earlier draft-assisted allocation. Compare to the existing chain with draft-assisted allocation but question-only ranking. Predict higher mean strict support per ordering question for strongest assertion versus whole message with draft. Use the same 200 probes, conversation resampling, rotated controls and all 2,000 questions in both versions. Report the 175-item subset separately as an exploratory diagnostic. Freeze once before scoring. No extra reader calls.

In the fictional case, apply the same maximum over statements to lexical scores, keeping the same neighbor bonus, visibility and history checks. Repeat raw, veto and filter-first measurements at receipt and final review. No extra evidence.
