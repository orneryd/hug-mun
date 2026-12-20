# Does searching inside an answer recover missing evidence?

AI-generated study · Codex · 20 December 2026 · Reused questions · Independent review pending

**Keep the original selection.** Searching for a likely answer near a question match found different words, but overall coverage fell from 20.59% to 19.03%. The paired change was −1.56 percentage points (95% interval −3.17 to +0.00012). Neither an improvement nor a reliable drop is established. This measures wording in retrieved evidence. No answers were generated or graded.

[Protocol](plan.md) · [Paired results](replies/comparison.csv) · [Attribution](replies/attribution.csv) · [Question counts](replies/terms.csv)

| How we chose a passage in each reply | Mean coverage | Improved / tied / worse than original |
|---|---:|---:|
| Original query match | 20.59% | 0 / 281 / 0 |
| Opening of reply | 20.68% | 93 / 132 / 56 |
| Look for a requested value within a matching sentence | 19.57% | 62 / 133 / 86 |
| Also allow context from the preceding sentence or request | 19.03% | 73 / 120 / 88 |
| Reallocate space around the original match | 20.29% | 60 / 142 / 79 |
| Reallocate space around the contextual match | 19.31% | 80 / 103 / 98 |

The contextual rule found words in excerpts with no question keyword on 62 questions. Their contribution averaged 2.18 points, compared with 2.41 for the simple opening. Clipping can remove question words. This diagnostic cannot establish semantic understanding.

## What changed

All 2,000 BEAM questions in the 100 conversations across four lengths used the [previously selected sources](../temporal-intact/methods.md), [dataset and evaluator](../beam-full/methods.md) and [cached BGE-M3 retrieval](../beam-m3/methods.md). For each question, freeze user spans, assistant IDs, order and total characters, including attribution. Caps were 24,000 user and 8,000 reply characters. Recheck HAS_REPLY in new embedded graphs. The 1,444 user-only cases are unaffected, 267 have no usable citation target and 289 include assistant sources. All six methods preserved every required source on the same 96 of 289. Eight have no measurable terms. On the other 281, average the fraction of non-question rubric terms from full cited replies retained in excerpts of those replies. Original and corrected results coincide. Paired percentile intervals use 10,000 conversation resamples within length, seed 20261220. Multiple exploratory comparisons.

The [selector](../../../scripts/ledger-first/answer_spans.py) looks for times, quantities, names and actions by pattern. These are hints. The preceding eligible sentence and full parent request can supply question terms even when outside the visible excerpt. The splitter skips very short or long sentences. Windows may cut words. Redistribution uses parent and reply keyword overlap and keeps 25–420 characters per reply. The [scorer](../../../scripts/ledger-first/answer_spans_score.py) checks packet digests, identical sources and charges and baseline reproduction. The reference labels enter only after sealing.

Brahim Touayouch, Mirette Moawad and Dmitry Akulov, [SABET-QA, v2, §6, p. 8](https://arxiv.org/pdf/2608.20083v2#page=8), accessed 20 December 2026, link entity and time slot refinement to fact retrieval. This test uses independent deterministic rules on conversational replies. It does not reproduce their learned method.

## Which witness changed the conclusion?

The [fictional route test](../temporal-agreement/routes-plan.md) kept the initial vehicle registry and two relays outside the independent report count. [All eight subsets](police/sightings.csv) of the three late registry sightings gave 11/18 correct unique vehicles on arrival and 15/18 at the final cutoff. Seven then three were ambiguous and withheld. No incorrect choices, conflicts or exclusions of the true vehicle. These are dependent observations on one small fixture.

An exploratory [subset search](../../../scripts/ledger-first/answer_spans_police.py) without late sightings found that report **r17** at receipt 23 was necessary at that instant for all four delayed identifications. It sufficed alongside r11 or r16 to resolve that report. For r10 and r15, the smallest supporting sets each needed three other reports including r17. The remaining r06, r19 and r20 still had two, two and three options. This is conditional on the initial registry, road constraints, fixed extractions and consistent observations. [Smallest sets](police/support.csv) · [Choices before scoring](police/choices.csv)

## Reproduction

Starting [Hug-Mun dd7d90c](https://github.com/orneryd/hug-mun/tree/dd7d90c7102133a99c17ad4d5b1b711ac07e4d60) and [NornicDB 0a3ac8c](https://github.com/orneryd/NornicDB/tree/0a3ac8c898bf44101937263479975e502bdafe1d). Apple Silicon, Go 1.27.4, Python 3.12.16, Lean 4.23.0. With SCRATCH_ROOT pointing at the private prior runs, invoke [the replay](../../../scripts/ledger-first/replay-answer-spans.sh) with absolute paths to the database checkout and a fresh output directory. Replay matched all published tables and hashes for 12,000 selections. The first unit fixture supplied an unstemmed word to a stemmed interface. Correcting the fixture left the measurements unchanged.

[Four audited Lean declarations](../../../evidence/identity/AnswerSpans.lean) cover window bounds, width, preservation of the budget under equal charges and the requirement for some new evidence in a decisive subset given earlier ambiguity and fixed possible histories. They cannot establish the correctness of extraction or witness accounts.

This study was frozen before the change to experimental defaults. No guided pair selection, edge-to-edge links, AttentionIndex, title/body attention vote or paid inference. No manuscript changes.
