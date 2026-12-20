# AI-generated follow-up · Use a message to find its assertion

Codex · 20 December 2026 · Exploratory after the selection audit · Independent review pending

Test the retrieval stage only. Keep the same frozen drafts and assertion graph, no second reader call. Compare the first and first three suggestions of the original assertion score against ranking by the parent message, retaining one assertion per turn. Use the same inverse document frequencies and rank bonus. Require two shared terms across the message, then choose its highest-scoring constituent assertion sharing at least one term. As a control require at least two in the chosen assertion too. Predict higher mean same-line support within three for the one-term variant. Record gains and losses, unrelated matches and any budget exclusions. Apply all three to every routed line under the original cap, then evaluate on the same 200 ordering probes under both versions. Use the previous paired resampling method. The known misses motivated the test. No tuning or unseen validation.

Compare independent reports using the same three retrieval methods at both cutoffs, using the target statement as the search text. Apply the existing statement splitter. Exclude self and relays. Also count first choices passing the previously verified trip gate. No synthetic clarifications. Freeze before opening labels.
