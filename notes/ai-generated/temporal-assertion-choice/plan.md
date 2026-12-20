# AI-generated plan · One assertion per event

Codex · 19 December 2026 · Exploratory, reused conversations · Independent review pending

Freeze [79bd4f3](../temporal-source-witness/README.md). Keep all 200 temporal questions, the existing 24-turn, 16,000-character retrieval windows, and the same original and corrected-v1 rubrics. Before reading the questions, split each distinct visible user turn into source-addressed assertions and bind only dates inside the assertion. Do not fill years. Rank dated assertions per endpoint using the original and cached structured question. Keep at most six per endpoint. Both fresh prompts together must fit 16,000 characters. No new passage retrieval.

Run local Qwen3.5 9B Q4_K_M once per endpoint, without examples, asking for one assertion or abstention. Seed 20261219, temperature zero, thinking off. Keep input hashes, invalid replies and abstentions. Compare with the same shortlist's deterministic first item, the previous joint choices and the frozen pointer verifier. Distinguish the candidate pool, shortlist, selection, explicit dates, and checks for uncertainty and temporal role. Reject reuse of one assertion. Only code calculates absolute days. Seal before scoring. No retries on poor answers.

Primary prediction — strict Qwen selection improves on the previous zero correct durations on 150 numeric original labels without introducing an incorrect duration. Also compare against first choice, count complete source and calendar-day pairs out of 195 mapped questions, and report all 121 strict numeric labels in both views. Include abstentions as misses. Use paired 10,000 conversation resamples as before. A correct number does not establish correct retrieval. The combined change cannot isolate the prompt effect alone.

Use all 20 fictional reports separately, one example-free choice per report. Compare selection against deterministic extraction. Reuse identical single-report inputs at both cutoffs, show relays and unchanged vehicle joins separately. Check policy composition and elapsed days in Lean. Stop after the declared arms. No official run, paid inference, threshold tuning or promotion.
