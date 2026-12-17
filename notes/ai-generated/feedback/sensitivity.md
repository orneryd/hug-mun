# AI-generated follow-up · Cost and candidate limits

Codex · 17 December 2026 · Exploratory after seeing the main results · Independent review pending

The wider matrix reduced BGE-M3 self-feedback on 500K by one question. Before comparing again, restrict the models to MiniLM and BGE-M3 prefix, keep 40 hits per list and use a single common cap equal to the smallest distinct pool among the six configurations below or the preceding embedding study’s limit, whichever is smaller.

1. Each encoder supplies all three channels.
2. Each encoder borrows only the other’s keyword feedback. This requires one more five-hit vector call.
3. Each encoder supplies only the hybrid list and borrows both the dense and keyword lists. This uses three calls with 120 requested slots and still needs both embedding spaces.

Keep all other rules, splits and metrics unchanged. Check whether the direction of the main finding persists and whether the three-call version preserves the coverage of the four-call version. Treat this as a sensitivity analysis on seen data. Do not select a new default.
