# AI-generated protocol · Joint assertion selection

Codex · 18 December 2026 · Previously inspected development data · Independent review pending

Test whether selecting disjoint assertions together improves ordered matches over [independent Qwen fallback](../temporal-resolution/README.md) at 8446991. Predict more than 38 ordered matches on 195 mappable temporal questions, with ordered precision at least 38/110. Also compare to earlier first choice (45/148). Keep three ambiguous and two missing maps out of citation scoring only. Report the 19 requiring within-turn retrieval separately. Citation agreement identifies reports, never proves that the correct assertion was chosen.

Freeze the same 200 questions, visible user reports, search and question splitter. Segment before matching, retain source offsets and hide dates and answer quantities, preserving identifiers. Compare independent first choices, joint ranking restricted to different turns, joint ranking allowing separate spans in one turn, and a local Qwen tie-break for unresolved pairs only. Report same-coverage comparisons by truncating deterministic rankings to the number of assisted attempts, without reference labels. Keep model abstentions. No scoring data until selection and packets are frozen.

Test synthetic within-turn events, swapped mention order, identical or overlapping spans, different conversations, ambiguous references, questions and negation. Check eligibility, selection and elapsed-day arithmetic in Lean and embedded NornicDB. A proposed association cannot promote an uncertain date.

Grade the deterministic and assisted joint variants on the same 22 questions in 11 conversations. Compare with the earlier guarded, epoch and fallback conditions. Preserve the 16,000-character evidence cap, local Qwen reader, local Gemma mock judge, v1 rubric overlay and identical output for both rubric versions. Reuse exact requests by hash, unbatched, no paid services. Report exposure, coverage, changes and paired conversation bootstrap. One pass. Preserve failures. No tuning from scores. Label further diagnostics exploratory.
