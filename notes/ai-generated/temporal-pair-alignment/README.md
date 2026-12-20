# AI-generated study · Does the source help the judge recognize an event?

Codex · 20 December 2026 · Local mock evaluation on reused data · Independent review pending

**Keep the links. Be cautious about putting more words in the answer.** Source phrases raised mean recall by 1.76 percentage points, but quotes from the wrong conversation raised it by 1.16. The difference was too uncertain to establish that the relevant evidence improved recall. In the fictional case, keeping possible trips intact gave six additional correct early decisions with no extra errors.

[Methods, code and replication](methods.md) · [Full BEAM results](../beam-m3/README.md) · [Original example-free Qwen study](../temporal-assertion-choice/README.md)

## How much did each change help?

All 200 ordering questions have identical targets on original BEAM and corrected v1. Each row uses the same Luna answer order. The graph supplied earlier example-free Qwen choices. Local Gemma saw one proposed match at a time, with the authors’ greedy alignment procedure. Each question has equal weight in the percentages. The counts give every event equal weight.

| Answer shown to the judge | Matches / 1,536 | Recall | Precision | Normalized order |
| --- | ---: | ---: | ---: | ---: |
| Original lines | 621 | 41.89% | 41.72% | 40.94% |
| Remove list formatting | 638 | 43.05% | 42.89% | 41.55% |
| Cleaned + source phrases | 666 | 44.81% | 44.60% | 42.94% |
| Cleaned + deliberately unrelated phrases | 655 | 44.21% | 44.01% | 42.21% |
| Cleaned + clause splits | 661 | 44.62% | 40.24% | 41.16% |
| Cleaned + splits + source phrases | 692 | 46.49% | 42.04% | 42.74% |

The primary comparison favored adding the source phrase. Recall improved on 28 questions and fell on two. The paired 95% interval was +1.01 to +2.58 points. The follow-up with unrelated quotes changed the interpretation. Relevant versus unrelated was **+0.60 points** (−0.22 to +1.45) for recall and +0.73 (+0.19 to +1.35) for ordering. A misleading quote can also harm an otherwise valid line. The cause needs independent review.

Splitting and quoting together gained 65 expected events and lost 11 relative to cleaned lines. Precision fell 0.85 points (−2.15 to +0.46). Of the 191 extra boundaries, 25 parent lines earned multiple matches in the combined version. Eight original answers had too few lines to cover every event. Splitting reduced that count to seven and the unavoidable misses from 56 to 50. **Only 1/200 timelines was perfect in each condition.** In the 81 questions with no historical matches, the new judge accepted 175 of 574 raw events and 195 with both changes. No timeline in that group was complete.

[Results by group](summary.csv) · [Paired intervals](paired.csv) · [Capacity](capacity.csv) · [Per question](scores.csv)

## Why matching order matters

Gemma accepted 220 of 224 historical positive pairs in isolation. Only 138 of the 220 survived on the original drafts. For the other 82, the loop had already used the event on an earlier line in 44 cases, selected an earlier event for the same line in 34 and encountered both obstacles in four. Alternative descriptions may be valid. We cannot tell which match a reviewer would prefer from these votes alone.

The judge accepted a line from a different conversation for 15 of 1,536 targets on the first try. With up to four lines it accepted 43, with up to eight it accepted 79, and with all available lines it accepted 88 across 51 questions. This diagnostic allowed reuse. None of those answers were used for the primary comparisons. The 672 calibration probes reproduced 671 previous binary decisions.

[Competing matches](competition.csv) · [Exposure control](controls.csv) · [Calibration](repeat.csv) · [Historical menu experiment](../temporal-line-evidence/README.md)

## Two witnesses can agree about a car before we know which car

At 9:22 PM, 24 fictional histories fit the evidence. Reports 10 and 15 described the same car at Depot in every one of them. They could both be car 1 or both be car 2. Treating their lists separately also allowed two impossible combinations. The next sighting at East Gate narrowed the histories to 12 and changed 24 previously recorded conclusions.

| Question | Correct at receipt | Correct at final review |
| --- | ---: | ---: |
| Which vehicle? | 11/18 | 15/18 |
| Same vehicle, independent lists | 83/153 | 113/153 |
| Same vehicle, shared history | 89/153 | 113/153 |
| Which happened first, including ties? | 144/153 | 144/153 |

All remaining decisions were withheld, with zero wrong and zero conflicts. The six early gains comprised two same-vehicle and four different-vehicle decisions. Final review still left 40 identity comparisons, nine time comparisons and three individual identities open. Two relays stayed outside the direct observations. The prior maneuver control retained four positives and withheld 16.

NornicDB reproduced all 612 joint decisions at receipt and final review, including unknowns. Across 20 cutoffs, 2,856 relation checks agreed with Python. An overlap was rejected and asOf recovered all 182 earlier values at the snapshot before the first revision. The database did not invent a missing time. Hug-Mun enumerated histories under the fixture’s assumptions.

[Query](../../../scripts/ledger-first/pair-alignment.cypher) · [Version checks](projection.csv) · [Fictional results](reports.csv) · [Source reports](../temporal-agreement/reports.csv)

## Limits and next test

The nine Lean theorems concern formal matching and agreement rules. The executable replay checked 1,200 assignments and 1,224 fictional decisions. Neither verifies English meaning. We rebuilt the previous retrieval controls for all 2,000 questions. The 150 numeric controls retained [4 right, 4 wrong and 142 withheld on original versus 5 right, 3 wrong and 142 withheld on corrected](../temporal-operation-router/numeric.csv) for the reserve route. The other nine abilities received no new answer grades. The historical full-suite mean remains 62.43%.

Next, keep the official evaluator untouched and compare its first acceptable match with a joint assignment over the same candidate pairs. Blindly review disputed matches against original passages, including unrelated controls. A higher match count alone cannot establish that the answers improved.
