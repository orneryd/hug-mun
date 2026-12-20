# AI-generated study · Does knowing who acted help find the source?

Codex · 20 December 2026 · Reused development cases · Independent review pending

**No measurable benefit from recovering the actor here.** In an exploratory check, we got three more first choices right by changing how we ranked the same three statements. The uncertainty still allows a loss. No new answers or official grading. The [historical full-suite mean](../beam-m3/README.md) remains 62.43%.

## What happened to the missing names?

Imagine the source says “I collected the bike” and the answer says “You collected the bike.” A search can consider the same speaker for both. That still leaves a problem if the person collected the bike twice.

The [planned rule](plan.md) recovered all four intended hints and withheld the other 16 on [constructed examples](controls-scored.csv). But on 310 previously matched BEAM lines, the question and preceding excerpts supplied **zero** extra actor hints at width 384. The parser had already found an actor in 56 lines. An [exploratory test](follow-up.md) recognized “you” as a subject in 145 lines. That added 74 candidate agreements and changed zero first choices on those lines. We have no independent labels for who acted.

## Which source did the system choose?

We counted lines where the chosen excerpt belonged to a cited source and shared two terms with the expected event. The 310 lines come from 108 ordering questions where the numbers of events and citation groups agree. The source positions may still be misaligned. Both original BEAM and corrected v1 use the same ordering targets. Each pass has a 16,000-character limit.

| Rule | First of 192 | Within three at 192 | First of 384 | Within three at 384 |
| --- | ---: | ---: | ---: | ---: |
| Words and original hybrid rank | 51 | 79 | 48 | 71 |
| Add actors and both context cues | 51 | 79 | 48 | 71 |
| Recognize “you” in the answer | 51 | 79 | 48 | 70 |
| Downweight terms repeated across events | 51 | 78 | 50 | 70 |
| Reward matching word pairs | 52 | 78 | 49 | 69 |
| Both wording changes | 52 | 76 | 51 | 70 |
| Reorder only the original three | **53** | **79** | **51** | **71** |

The last rule changed the first-choice result on five questions at width 384. Four improved and one got worse. Mean support as a share of each question’s expected events changed by **+0.27 percentage points** (paired 95% interval −0.30 to +0.85). We selected this rule after seeing earlier results. It cannot recover evidence missing from the shortlist. [Primary](summary.csv) · [Follow-up](extra-summary.csv) · [Paired changes](extra-paired.csv)

Across all ten abilities, 1,444 of 2,000 questions had unambiguous user citations. At width 384 the protected order retained 1,304 of 6,389 cited turns in three choices. The explicit actor bonus recovered 1,306. Pure hybrid search retained 1,346. The respective numbers of questions with every citation present were 393, 397 and 388. [Coverage and exclusions](coverage.csv) · [Breakdown](extra-suite.csv)

## Fictional police reports

For each of 18 independent observations, find a second report describing the same vehicle. Exclude the report itself and two relays. Only 15 had a counterpart at receipt. All had one at final review.

| Search | Right / wrong / withheld at receipt | Right / wrong / withheld at final review |
| --- | --- | --- |
| Original word rank with or without actors | 9 / 7 / 2 | 11 / 7 / 0 |
| Reorder the original three | 10 / 6 / 2 | 11 / 7 / 0 |
| Also require agreement across histories | 8 / 0 / 10 | 13 / 0 / 5 |
| Search all feasible histories | **10 / 0 / 8** | **15 / 0 / 3** |

Vehicle identification separately resolved 11 at receipt and 15 after later evidence, with seven then three ambiguous, no wrong assignments and no conflicts. The [remaining ambiguity](../temporal-role-match/README.md) persists. [Individual choices](extra-reports-run.csv) · [Counts](extra-reports.csv)

**Next test.** Look for details that separate repeated actions by the same person. Compare the object, location and time attached to each action while keeping the original three sources available. Include a control where the date is a deadline. [Methods, sources and proof boundaries](methods.md)
