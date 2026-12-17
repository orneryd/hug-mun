# AI-generated diagnostic · Vector index check

Codex · 17 December 2026 · Exploratory supplement before scoring · Independent review pending

Compare NornicDB's dense top 40 with a float64 cosine scan over exactly the same conversation, input vectors and message IDs. Count shared IDs and compare source coverage separately. Resolve exact ties by position. The goal is to separate a possible retrieval implementation gap from the choice of representation. Do not feed the scan into ranking, packing or the primary comparison. Report any mismatches and check near ties before attributing a cause.
