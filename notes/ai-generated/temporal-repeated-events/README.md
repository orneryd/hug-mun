# AI-generated study · Which pickup did you mean?

Codex · 20 December 2026 · Reused development cases · Independent review pending

**Changing how much of each statement we showed helped more than comparing event fields.** The wider search kept more cited messages. The narrower search retained more words from the expected answers. No fresh model answers or official judging. The [historical full-suite mean](../beam-m3/README.md) remains 62.43%.

## Same space, different evidence

We can give every message a short excerpt, then spend the remaining space on the strongest statements. An exploratory version also considers how much space each expansion costs. Both passes have separate 16,000-character limits. The table counts questions with evidence at every cited user message, out of 1,444 with unambiguous citations. One whole statement at a citation could be about the wrong subject.

| Search width and rule | Some text at every citation | A whole statement at every citation | Mean reference words retained |
| --- | ---: | ---: | ---: |
| 384 messages, previous | 1,256 | 526 | 54.77% |
| 384, whole statements only | 1,045 | 1,045 | 69.05% |
| 384, reserve 32 characters | 1,256 | 933 | 67.56% |
| 384, reserve 16 and consider cost | **1,256** | **1,035** | **68.61%** |
| 192 messages, previous | 1,141 | 881 | 73.41% |
| 192, reserve 16 and consider cost | **1,141** | **1,103** | **73.54%** |

We checked all 2,000 questions across ten abilities in both BEAM versions. For 1,356 questions we could find at least one expected answer term at a cited user message after removing words in the question. The last column averages the fraction retained per question. The three corrected rubrics gave identical aggregate results for this diagnostic. They may still affect grading.

**How much was just extra text?** On 856 questions where both comparisons were possible, the cost-aware rule at width 384 recovered 14.06 percentage points more target words. It also recovered 11.35 points more words taken from another conversation. The difference was **+2.71 points** (paired 95% interval +0.58 to +4.81). At 192 it was +1.43 points (−0.74 to +3.69). These are exploratory. [All layouts](alternative/packet-summary.csv) · [By ability](content.csv) · [Matched comparison](matched-content.csv)

## Can the graph distinguish two pickups?

The rule treated the date the bike was collected separately from the date it was due. It also compared the action, object, modifiers and place. It chose the intended source or withheld on all [16 constructed contrasts](controls-scored.csv). On conversations, a rule that gets the examples right can still miss what matters.

Of 310 previously matched draft lines on 108 ordering questions, 264 had supporting words in their cited messages somewhere in the full assertion graph. Requiring two words shared with the draft as well reduced that opportunity to 189. The earlier 384-message evidence packet showed 179 and 120 respectively. [Line audit](trace.csv)

| Width 384 | First choice supported | Within three |
| --- | ---: | ---: |
| Previous protected sources | 51 | 71 |
| Reorder those sources by fields | 51 | 71 |
| Search complete assertions in the same turns | 49 | 73 |
| Search every user assertion | 49 | 73 |
| Also rerank by fields | 48 | 73 |

The primary comparison improved one question and hurt one. Mean first-choice support changed by +0.10 points (−0.24 to +0.56). We divide by the expected event count of each question. Searching every assertion changed pooled support from 267 to 296 out of 1,536 events across 200 questions. Unrelated matches also rose from seven to thirteen. Pooled matching can give one line credit for another’s evidence. [Scores](summary.csv) · [Changes](paired.csv)

The planned 32-character layout changed pooled support from 643 to 650 across the entire packet at width 384, +0.22 points (−1.72 to +2.25). The exploratory cost-aware layout reached 658. With the stricter word threshold it rose from 505 to 551, +2.81 points (+0.66 to +4.93). [Intervals](alternative/packet-paired.csv)

## Fictional police reports

All 20 original reports remained intact whenever visible in each layout. The field rule left word ranking unchanged. At receipt the text linked nine correctly, seven incorrectly and withheld two. At final review that became 11, seven and zero. Only 15 had a second independent observation at receipt. All 18 did by final review.

Searching all feasible histories linked ten correctly at receipt and 15 at final review with no wrong links. Eight then three were withheld. Vehicle identification separately resolved 11 then 15, leaving seven then three ambiguous with no wrong assignments or conflicts. The [three unresolved identities](../temporal-role-match/README.md) still need more observations. [Report decisions](reports-run.csv) · [Totals](reports.csv)

**Next test.** Give the reader the short and expanded evidence layouts in separate runs on the same questions. Check whether the extra detail fixes answers or distracts from the correct event. Preserve the original scoring and test cases where a plan and an occurrence both appear. [Methods and proof boundaries](methods.md)
