# AI-generated study · Which parts of a timeline can we recover?

Codex · 20 December 2026 · Reused BEAM conversations and fictional reports · Independent review pending

**Overlapping windows found more individual sources and fewer complete timelines.** Keep the previous search for now. In the fictional reports, checking a whole trip and treating a poor plate reading as uncertain helped. Several different trips still fit the evidence. The earlier [graded BEAM score](../beam-m3/README.md) stays at 62.43%. These experiments checked evidence and constraints without a new answer model or judge.

## BEAM

Every method could return up to 16,000 characters. A complete set includes at least one alternative for each required source group. The pair check also requires matching words in each excerpt and the listed order. It applies to 108 questions whose group counts match the rubric length. This is a rough test of evidence quality. It can penalize paraphrases or give credit for unrelated text.

| Search | Group hits / 2,745 | Complete / 200 | Ordered pairs / 2,976 |
| --- | ---: | ---: | ---: |
| Previous, 192 reports | 1,358 | 57 | 385 |
| New ranking, 192 | 1,382 | 52 | 360 |
| Separate windows with action cues, 192 | 1,388 | 55 | 354 |
| Overlapping windows with action cues, 192 | 1,391 | 54 | 341 |
| Protected first 192 with more room for the first 96, 288 | 1,662 | 69 | 360 |
| Previous, 384 | 1,882 | 88 | 307 |
| New ranking, 384 | 1,837 | 89 | 313 |
| Overlapping windows with action cues, 384 | 1,859 | 83 | 280 |

The primary 192-report comparison gained four complete sets and lost seven. The paired 95% interval for the change spans −4.5 to +1.5 percentage points. Comparing overlapping to separate windows with the same action cues gained one set and lost two. At 384 the best observed complete count beat its same-width baseline by one, with a −2.5 to +4 point interval. The wider packet loses detail. No tested method improved both primary counts.

The exploratory 288-report allocation kept every original candidate. Giving the first 96 twice the weight raised ordered pairs from 287 to 360 versus equal shares, with 69 complete sets either way. That still lost 25 pairs against the 192 baseline. The change in mean pair share relative to equal allocation was +2.27 points with a +0.66 to +4.14 interval. Treat this as a lead on reused data.

Across all ten abilities the primary method and baseline both included every cited turn for 1,101 of 1,444 questions with unambiguous user citations. The calendar check stayed at 116/195. Both rubric versions have identical ordering targets. Replaying the earlier date-preserving duration decisions gave 4 correct, 4 wrong and 142 withheld on original and 5 correct, 3 wrong and 142 withheld on corrected v1. The three corrections affect duration text only.

[All variants and lengths](summary.csv) · [Paired comparisons](paired.csv) · [Per-question results](questions.csv) · [Whole-suite citation checks](citations.csv)

## One missing citation and two meanings of order

Even with every user message available, 2,744 of 2,745 ordering groups have a source. The seventh group in [10M-06-5](unmapped.csv) contains the placeholder `--`. Four user turns with closely related vocabulary appear before the first listed group. None has an explicit time anchor in the message metadata. Substituting one would require a separate review. Neither dataset was changed.

An exploratory [ordering audit](representable.csv) let every cited alternative compete. Of 200 questions, 199 had all groups represented, 163 allowed the listed sequence with ties and 160 allowed strictly increasing user-message positions. Among the 108 with equal rubric and group lengths these counts were 107, 92 and 89. This does **not** show 40 bad questions. Source groups may be listed differently from the expected answer, a report may describe an earlier event and one report can support more than one item. The [official scorer](../beam-full/methods.md) compares answers to rubric items. It does not require our citation sequence.

## Fictional reports

At each cutoff we checked which vehicles could make the entire trip given the reported locations, clock ranges, known vehicles and minimum travel times. We tested 18 direct reports and kept two relays out of the independent evidence. The 153 comparisons include true ties.

| Policy | Correct / wrong / open at receipt | Correct / wrong / open at final review | Correct time comparisons at receipt / final |
| --- | ---: | ---: | ---: |
| Previous checked vehicle and travel controls | 6 / 0 / 12 | 11 / 0 / 7 | 136 / 140 |
| Individual plate and anchor checks | 10 / 1 / 7 | 14 / 0 / 4 | 136 / 124 |
| Fewest conflicting tag readings across the trip | 10 / 2 / 6 | 15 / 0 / 3 | 144 / 144 |
| Allow one additional tag error | 7 / 0 / 11 | 13 / 0 / 5 | 144 / 144 |
| Treat visibility warnings as uncertain, exploratory | **11 / 0 / 7** | **15 / 0 / 3** | **144 / 144** |

Every unresolved vehicle in the last three rows was ambiguous. The individual final checks had one conflicting and three ambiguous reports. The previous controls included two unknowns at both cutoffs. No policy reversed a time comparison. The joint policies left nine comparisons open and identified 15 exact minutes with three unresolved. The movement control still found four maneuvers, with zero false positives and 16 abstentions. These comparisons reuse earlier extraction and have different assumptions about clocks and vehicle coverage.

**How a mistake spread.** A witness mentioned glare when reading a plate. Treating all characters as reliable assigned report 15 to the wrong vehicle. Travel constraints then ruled that vehicle out for report 16, causing another wrong answer. After discounting the affected tag, the system withheld both assignments at receipt. Later evidence resolved them. We added the warning rule after seeing this failure.

In 15 one-plate perturbations, changing a tag without adding a warning still caused four wrong early and two wrong final assignments with the visibility policy. When each changed tag carried an explicit warning there were zero errors, with 109 early and 47 final abstentions across 270 report decisions per cutoff. These repeated decisions are highly dependent. The study cannot estimate real-world accuracy.

[Vehicle results](police-summary.csv) · [Report choices](tracks.csv) · [Stress tests](stress-summary.csv) · [Pair outcomes](revision-order.csv) · [Example alternative trips](witnesses.csv)

## What would settle the remaining cases?

There are **180** different final trips compatible with the visibility rule. One late witness’s time spans minutes 9–13 and any of three vehicles could fit. We tested all 64 subsets of the six fields that vary between trips. Among fixed sets of exact field questions, three vehicle confirmations settle all identities (reports 6, 19 and 20). Three clock confirmations settle every ordering comparison (reports 5, 16 and 20). Guaranteeing both for every possible reply required all six. This is a requirement under this model and question format. No answers were supplied to the experiment.

[All 64 combinations](distinguish.csv) · [Methods, sources, proofs and reproduction](methods.md)

Next, separate report order, occurrence order and rubric order in the BEAM audit. For ambiguous trips, rank follow-up questions by the different conclusions they can resolve. Keep original observations and expose which facts would change when a source is corrected.
