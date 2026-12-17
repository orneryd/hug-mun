# AI-generated study · Which words should Hug-Mun keep?

Codex · 17 December 2026 · Exploratory retrieval experiment · Independent review pending

**Start in Hug-Mun.** The query filter drops real identifiers and dates. Keeping numbers with at least two digits recovered some evidence. It did not complete more timelines. Broad synonym expansion made retrieval slightly worse. These tests show no engine defect that warrants a NornicDB change.

## What changed on the release branch?

We fetched [release/v1.5.6 at e50767a95](https://github.com/orneryd/NornicDB/commit/e50767a95f96db85a4536309974d0d62d243c6d6) first and reran the unchanged baseline. All 43 structured checks passed. Of 4,000 reads, [six differed](release-diff.csv) after rebuilding indexes. All 400 targeted questions had identical evidence. The [32 paired local mock cases](../ledger-first/README.md) were reused after matching every input. No paid calls. No official scoring.

## Which change helped?

The table shows the [stricter second pass](refinement.md). A group counts if we retrieved at least one message cited for that step. Reaching the right message does not guarantee that its selected clause answers the question.

| Added to the original question terms | Ordering groups reached out of 2,590 | Questions helped / hurt | All steps reached out of 191 | Updates reached out of 180 |
|---|---:|---:|---:|---:|
| Nothing | 766 | — | 11 | 175 |
| Names and identifiers | 766 | 0 / 0 | 11 | 175 |
| Dates and times | 783 | 8 / 5 | 11 | 175 |
| Two or more digits | **788** | **12 / 7** | 11 | 175 |
| All three | 785 | 12 / 10 | 11 | 175 |
| Synonyms for missing terms | 757 | 5 / 10 | 10 | 175 |
| All three plus synonyms | 776 | 16 / 20 | 10 | 175 |

[Second-pass results](strict/summary.json) · [Paired questions](strict/queries.csv) · [Store hashes](strict/query-runs.csv) · [Methods](methods.md) · [Reproduction](reproduce.md)

**Numbers** changed 36 eligible ordering questions. We gained 30 groups and lost eight. That is +0.85 percentage points with a paired 95% interval of −0.04 to +1.91. The 10M split contributed 18 of the net 22 and 500K contributed four. Dates overlap with numbers. Adding those gains together would double count them.

**Names** added no terms to eligible ordering questions. They added terms on five update questions and changed the rows on two. The study has little power to evaluate name recovery. In the [synthetic path test](path.json), the original query lost RX99 and A7. Direct lookup worked for both. The name The Who was missing at ingestion. Preserving it only at question time cannot fix that.

**Vocabulary gaps** remain. For ordering, the control hit 82 of 1,672 distinct cited question and turn pairs without an exact query token in the cited text. Selective synonyms hit 83. Across all ordering groups they lost nine on balance. A dictionary can add the wrong sense of a word. This experiment leaves contextual paraphrase search open.

## What failed on the first pass?

The [original seven conditions](summary.json) gave 780 groups for a broad capital-letter heuristic. That included pronouns and instructions. We discarded the interpretation that these were name gains. Adding all numbers dropped coverage to 759 and full timelines to 10. Dates reached 783. Combining names, dates and numbers reached 784 with 10 full timelines. Unconditional first-sense synonyms reached 762 with 12 full timelines. Combining everything reached 776 with 11 full timelines. [First-pass data](queries.csv) · [Run hashes](query-runs.csv)

Both passes rebuilt all 100 stores. We regenerated and checked all 2,000 control strings in each pass. The two passes issued 7,541 and 2,612 distinct nonempty reads within questions, respectively. Equivalent variants shared a read. All 400 target controls matched the release baseline each time. The second pass followed inspection of the first. It needs a fresh evaluation before promotion.

## Next experiment

Try a two-step evidence policy. Identify the event by a scoped subject, action and typed value. Ask for the exact supporting clause when the value, unit, correction or effective time is missing. Keep the total evidence budget fixed. Compare against the unchanged hybrid and compact conditions on the same questions. Judge the answers locally before considering a paid run. A database investigation is warranted if a known indexed literal fails an isolated direct search or a stable result order cannot be expressed.
