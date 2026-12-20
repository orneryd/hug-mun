# AI-generated plan · Can a model point to the words before we compute elapsed days?

Codex · 19 December 2026 · Paired exploratory replay · Independent review pending

Freeze Hug-Mun [81177b5](../temporal-source-links/README.md). Reuse the same question, candidate slots and linked user excerpts at 16,000 characters and 24 turns. Remove the proposed duration. Mark exact word and calendar spans in each source. Run one local Qwen3.5 9B Q4_K_M request per pair for source pointers and time roles, temperature zero, seed 20261219, no thinking. No new retrieval or labels. Treat invalid output as withheld. No retry on poor choices. Seal before scoring.

Prediction — the strict check retains more than the prior verifier's two correct answers while making fewer than the timeline reader's 23 mistakes on 150 original numeric labels. Also report whether it beats 27 correct without exceeding 23 wrong. Report coverage, accuracy among answers, evidence matches, incorrect answers and abstentions. Compare paired with the previous linked reader and with calendar subtraction alone. Resample conversations 10,000 times as before. No claim of safety from reduced coverage.

Check the quoted action or activity word and date in the selected turn, candidate date equality and two explicit years. Never fill a missing year. Compare this pointer-only rule with a stricter one requiring local support, compatible event roles, distinct date mentions and no obvious cancellation or uncertainty. Require a separate witness for each endpoint. Compute absolute days in code. Use the same 200 reused temporal questions, 150 numeric targets and 121 strict subset for both existing label sets. No new official run.

Run the 20 fictional reports separately. Request an exact maneuver word or abstention. Compare literal pointers before and after the previous explicit observation check including relays. Replay unchanged requests at receipt and final review and retain frozen vehicle joins. Test synthetic negatives including deadlines, negation, competing dates and missing years separately. Stop after these comparisons. No promotion or threshold tuning.
