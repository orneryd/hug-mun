# AI-generated protocol · Embeddings and event evidence

Codex · 17 December 2026 · Exploratory on previously examined data · Independent review pending

Predict more complete questions with BGE-M3 than MiniLM using the same message prefixes. Compare BGE-small-en-v1.5 as a second reference. Use original question wording without model prompts. Cut all primary inputs to the original MiniLM 256-token span including special tokens. Separately replace truncated M3 inputs with full text. Reuse untouched vectors. Never mix vector spaces. Keep original text for keyword retrieval, reranking and packing.

Use the [previous extraction](../ordering/methods.md), user messages only, 70 questions per split. Primary outcome per split is coverage of every cited group in 20,000 characters after [focused feedback and alternating section openings](../query/methods.md). Exclude the eight ambiguous 1M questions from the main result and show strict and permissive bounds on all 70. Pair by question and resample conversations as before. Count partial groups and inspect individual gains and losses. These are retrieval measures only.

Build fresh isolated indexes per encoder and split with the same pinned NornicDB. Search within conversation. Compare dense top 40, merged hybrid/keyword/vector (40 each), reranked text alone, and packed evidence. Test both original keywords and focused feedback with each model's own top five vector hits. Match the reranker count to the smallest union across the eight conditions per question. Keep the same MS MARCO model and reuse identical pair scores. Prior totals under other caps serve as historical checks only.

Stop after both splits pass integrity checks for all four encodings. Retry transport failures, split oversized batches and record failures. Do not drop failed queries or tune after scoring. Keep reference labels out of selection. Preserve the previous run and the manuscript.
