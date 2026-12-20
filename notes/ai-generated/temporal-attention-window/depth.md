# AI-generated amendment · Fill the character budget

Codex · 19 December 2026 · Before scoring or generating any new choices · Independent review pending

The original rankings exhausted their candidate lists. Packing alone used a mean of 6,759 characters at 32k / 24 and 10,043 at 32k / 48. Add two exploratory arms. Start with the same protected prefix, continue the same stream, then append the remaining turns in decreasing whole-query cosine order, preserving original order on ties. Admit whole passages while they fit, with no additional turn cap. Compare 16,000 to 32,000 with this same deeper retrieval policy. It changes search depth against the primary arms and therefore cannot replace them. Keep endpoint budgets, scoring, five candidates and stop rule as in the [plan](plan.md).
