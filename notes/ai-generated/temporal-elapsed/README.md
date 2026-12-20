# AI-generated study · Can we know how long without knowing the year?

Codex · 19–20 December 2026 · Reused development data · Independent review pending

**Sometimes, if the evidence limits the possibilities.** Our rule found no qualifying link in these selected BEAM passages. It added zero checked answers. Combining different readers’ endpoints found one more matching pair in the recursive view under the same cap, from 60 to 61 of 195. The [full-suite score](../beam-m3/README.md) is unchanged.

## One example

Take December 31, 2024 and January 2, year unknown. Under a seven-day limit the only possible absolute gap is two days. Requiring both events to be in 2024 gives 364 days. Allowing up to 365 days leaves both possibilities. If the first event is explicitly earlier, January 2, 2024 is ruled out. This experiment uses absolute differences without inferring event order.

Among the [60 source matches](../temporal-date-links/coverage.csv), 42 lacked a pair with two explicit years. The recursive search produced the following results on those 42. These are post-scoring availability counts using the matching candidates. They cannot be used to pick an answer at query time.

| Assumption for partial dates | At least one unique gap | Also passed role and caution checks |
| --- | ---: | ---: |
| Source evidence only | 0 | 0 |
| Same year | 42 | 8 |
| At most 7 days | 14 | 3 |
| At most 31 days | 26 | 6 |
| At most 90 days | 37 | 8 |
| At most 180 days | 41 | 8 |
| At most 365 days | 0 | 0 |

All 42 admitted more than one gap at 365 days. At 180 days one question still had competing gaps. Of 450 selected pairs across both views and readers, 436 used separate messages. Our text binding rule only works inside one message. That is a limitation of the rule, with no implication that the benchmark lacks supporting evidence.

[Calendar results](availability.csv) · [Individual cases](missing.csv) · [All decisions](answers.csv)

## Answer accuracy

Right / wrong / withheld on 150 numeric temporal questions in the recursive view. The comparison starts from the [disjoint date-link reader](../temporal-date-links/README.md), which allowed one extra incorrect checked answer for the first result. It is an experimental baseline.

| Approach | Original | Corrected v1 |
| --- | ---: | ---: |
| First result, checked | 4 / 5 / 141 | 5 / 4 / 141 |
| First result, 90-day assumption | 10 / 5 / 135 | 11 / 4 / 135 |
| Qwen, checked | 3 / 2 / 145 | 4 / 1 / 145 |
| Qwen, 90-day assumption | 6 / 4 / 140 | 7 / 3 / 140 |
| Combined endpoints, 90-day assumption | 13 / 8 / 129 | 14 / 7 / 129 |

The first-result 90-day gain was six additional correct answers with a paired 95% interval of +1.32 to +7.38 percentage points. Qwen added three correct answers and two errors. Restricting promotion to explicit evidence or agreement added nothing. A 90-day assumption can be useful when supplied by the user. We have no basis for applying it by default.

[Both rubrics and 121-label subset](scores.csv) · [Changed cases](changes.csv) · [Combined endpoint results](cross/scores.csv)

## Did the wrong year cause the errors?

The released chat includes 1,789 nonempty time anchors among 163,559 user turns. All parsed after supporting dates such as March-15-2024. The user text contained the same full date in 319 of those turns. This is a metadata audit. We kept those fields out of retrieval and predictions.

Using the nearest complete date in the visible text gave the first reader five additional correct answers and one new error. Qwen gained two correct answers and four errors. In all five new error decisions, across four questions, at least one selected message missed the corresponding cited turn. In three decisions, no represented gap of up to 365 days produced the target number. Two of the errors had a compatible source pair available from another selection. Filling years alone cannot resolve all these errors.

Using only dates in the same message gave the first reader no additional eligible answers on the numeric subset. It gave Qwen one extra correct provisional answer and no extra errors. Both additions and errors are relative to each reader’s explicit baseline.

[Metadata counts](metadata.csv) · [Placement outcomes](anchor/placements.csv) · [Anchor scores](anchor/scores.csv) · [Endpoint diagnosis](cross/errors.csv)

## Can the two readers supply different endpoints?

| Maximum pairs kept | Date-preserving view | Recursive view |
| --- | ---: | ---: |
| Two, original choices | 60 / 195 | 60 / 195 |
| Two, after recombining | 60 / 195 | 61 / 195 |
| Four, after recombining | 63 / 195 | 61 / 195 |

The recursive two-pair gain was one with no losses, paired 95% interval 0 to +1.55 points. The date-preserving view gained two and lost two under the same cap. With the 90-day assumption, taking the top recombination added three correct answers and three errors versus the first reader. Keep competing links available. Do not replace the checked reader on these results.

[Source matches](cross/coverage.csv) · [Per-question hits](cross/hits.csv)

## Fictional reports

Clock accuracy was identical at receipt and after later evidence. Exclude the two relays from the 18 first-hand reports. No wrong times or conflicting clocks occurred.

| Timing rule | Correct / withheld | Correct vehicle and time at receipt → later |
| --- | ---: | ---: |
| Explicit or relative time | 6 / 12 | 2 → 4 |
| Under 10 minutes before receipt | 13 / 5 | 5 → 9 |
| Under 12 hours | 15 / 3 | 5 → 9 |
| Under 24 hours | 6 / 12 | 2 → 4 |
| Nearest explicit report clock | 15 / 3 | 5 → 9 |

A 24-hour interval left nine clocks ambiguous. The 10-minute limit excluded two delayed reports. The nearest-clock result is a heuristic on a short fictional incident. Correct vehicle assignments rose from 6 to 11, ambiguous fell from 10 to 5, two stayed unknown, and total withholding fell from 12 to 7. No incorrect vehicles or conflicts occurred. The movement check retained all four maneuvers without false positives and withheld 16 of 20 at each cutoff.

[Clock details](clocks.csv) · [Nearest clock](anchor/clocks.csv) · [Movement](motion.csv)

**Next test.** Bind each endpoint to the particular instance of an activity before pairing it. Require evidence that a start and a finish refer to the same project, trip or transaction. Measure whether this removes the new false pairs while preserving the additional source matches.

[Methods, proofs and reproduction](methods.md)
