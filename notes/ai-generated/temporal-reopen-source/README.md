# AI-generated study · Does reading the whole statement help?

Codex · 20 December 2026 · Reused development conversations · Independent review pending

**Keep the links, and keep the broad search.** Restoring the full wording helped us find matching words. Qwen’s timeline choices showed no clear improvement. The main loss happened before the reader saw the evidence. The shortlist retained every required source for just 4 of 200 questions, down from 57. The [previous full-suite score](../beam-m3/README.md) remains unchanged.

## Where evidence went missing

Each row shows a different way to use the same 16,000-character allowance. The first two columns only ask whether the cited messages were present. The last two also require two shared word stems in an excerpt. Only 108 questions have an aligned description for each group. An ordered pair needs both groups represented in the right order. These checks can miss paraphrases and reward irrelevant wording.

| Date-preserving search | Groups / 2,745 | Complete sets / 200 | Word matches / 783 | Ordered pairs / 2,976 |
| --- | ---: | ---: | ---: | ---: |
| Broad excerpts | 1,358 | 57 | 280 | 385 |
| Keep 24 excerpts | 423 | 4 | 86 | 38 |
| Restore those 24 statements | 423 | 4 | 97 | 44 |
| Qwen selects from excerpts | 112 | 1 | 23 | 7 |
| Qwen selects from restored statements | 127 | 0 | 24 | 6 |

This tests a concise, example-free selection prompt. Asking for a short timeline may itself discourage recall. Across the aligned questions, the mean change in supported pair share was −0.015 percentage points, with a paired 95% interval of −0.26 to +0.20. Two questions improved and three declined. Neither reader output reversed a supported pair. Almost all pairs were missing. When we scored both lists using full text, the excerpt reader had 26 word matches and the full reader had 24. More visible words can change the result independently of selection.

The 16-question pilot included 15 ordering prompts. On its eight aligned questions the readers got 1 versus 0 pairs out of 368. On the remaining 100 aligned questions both got 6 of 2,608. All 468 local inputs had 24 candidates and used at most 5,493 characters or 1,232 prompt tokens. Across 234 paired prompts there were 17 abstentions, one repeated letter and no invalid outputs. The 34 other prompts contribute to the citation audit only.

## Can we restore text without shrinking the search?

| Fill the remaining space | Complete sets | Word matches | Ordered pairs |
| --- | ---: | ---: | ---: |
| Restore 24, then add ranked excerpts | 56 | 286 | 391 |
| Restore 24, reserve room for more messages | 57 | 278 | 370 |
| Equal shares with unused space redistributed | 57 | 281 | 384 |
| Double the first quarter’s share | 57 | 277 | 371 |
| Also use words from nearby messages | 57 | 279 | 384 |

No method improved both word matches and ordered pairs while retaining all 57 sets. Ranked filling gained six pairs but lost one complete question. Its paired mean change was +0.62 points with an interval of −0.03 to +1.42. The recursive search started with 55 complete sets and 356 pairs. Reserving room kept 55 and reached 359, with six reversals versus three. These small changes do not justify switching the default.

Across 2,000 prompts, 1,444 have unambiguous user citations. The broad date-preserving search retained all cited turns for 1,101. The shortlist retained 1,050. All three later allocation controls retained 1,101. Recursive results were 1,140, 1,084 and 1,140 respectively.

Original and corrected v1 ordering rubrics agree. We separately rescored the same [duration predictions](../temporal-operation-router/numeric.csv). On 150 targets the date-preserving policy got 4 right, 4 wrong and withheld 142 on original, then 5 right, 3 wrong and withheld 142 on corrected. These are reused decisions. No new judge or paid calls.

## Fictional reports

Of 20 reports, 18 are direct. The 37 pairs involving relays are excluded. All other pairs count, including true ties.

| Assumptions | Correct at receipt / 153 | Correct at final review / 153 | Wrong at either cutoff | Withheld at receipt → final |
| --- | ---: | ---: | ---: | ---: |
| Explicit times | 15 | 15 | 0 | 138 → 138 |
| 12-hour lookback and ±2 minutes for approximate clocks | 132 | 132 | 0 | 21 → 21 |
| Also assume the current incident | 132 | 132 | 0 | 21 → 21 |
| Also assume a tracked vehicle and minimum travel times | 136 | 140 | 0 | 17 → 13 |

One witness reported a vehicle near Glass Bridge “earlier tonight.” The road map and known vehicle locations narrowed the window to minutes 8–26, then 8–16 after later reports. The hidden time was minute 10. All eight additional final comparisons depend on this one case. An untracked vehicle could invalidate the bounds.

Vehicle decisions stayed at 6 then 11 correct, 10 then 5 ambiguous, 2 unknown and zero incorrect or conflicting. This leaves 12 then 7 direct reports unresolved. The motion rule found all four marked maneuvers at each cutoff with no false positives and 16 abstentions. [Vehicle control](../temporal-elapsed/clocks.csv) and [motion control](../temporal-elapsed/motion.csv) reproduced byte for byte.

## Next test

Break the conversation into overlapping time windows. Keep a source-linked candidate for each distinct action before asking a reader to combine the windows. Check repeated descriptions and separate repeated occurrences. An exploratory count found 35 questions with more than 24 source groups. Together they account for 1,215 of 2,745 groups and no complete sets in the broad view. A single message can support more than one group, so this count alone cannot establish a hard ceiling.

[Methods and proof limits](methods.md) · [Summary](summary.csv) · [Per-question counts](questions.csv) · [Paired intervals](comparisons.csv) · [Citation audit](citations.csv) · [Fictional order](police-order.csv) · [Clock windows](ranges.csv)
