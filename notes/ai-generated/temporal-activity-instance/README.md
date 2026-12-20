# AI-generated study · Which date belongs to this event?

Codex · 20 December 2026 · Reused development data · Independent review pending

**Keep competing dates for search. Hold off on changing the answer rule.** In the date-preserving view, the two returned pairs contained a match on 75 of 195 questions, up from 60. The recursive view reached 73, up from 61. The identity bonus failed its primary test. The gains came from an exploratory follow-up. Neither result is an answer score. The [full-suite result](../beam-m3/README.md) remains unchanged.

## Why keep two dates?

Imagine “I finished testing February 1, ahead of the February 8 deadline.” Deciding which date belongs to testing throws one away. Keeping both links lets a completion question and a deadline question find the same sentence. Each date still needs evidence for the role the question asks about.

| Both cited messages and compatible dates, out of 195 | Date-preserving | Recursive |
| --- | ---: | ---: |
| Available in visible dated assertions | 123 | 122 |
| Available in six candidates per endpoint | 99 | 98 |
| Available after local date choice | 85 | 84 |
| Previous method, two returned pairs | 60 | 61 |
| More candidate combinations, two returned | 67 | 66 |
| Also reward identity evidence | 67 | 66 |
| Require identity evidence | 25 | 26 |
| Follow-up scoring with local date choice | 69 | 66 |
| Same scoring with competing dates | **75** | **73** |
| Only the first of those two pairs | 57 | 59 |

With scoring held fixed, keeping competing dates gained seven and lost one in the date-preserving view, paired 95% interval +0.51 to +6.60 percentage points. Recursive gained eight and lost one, +0.52 to +7.14 points. The first choice improved by only one and two respectively. Preserving the wider method’s first pair and changing only the backup reached 70 and 68.

Of the 120 date-preserving misses, 72 lacked a compatible pair in the visible dated assertions, 24 lost it at shortlisting and 24 lost it at selection. A match can still point to the wrong action in the right message.

[Comparison against previous method and fixed scoring](control.csv) · [Stages](stages.csv) · [Question outcomes](funnel.csv) · [Initial test](coverage.csv)

## Why were 72 pairs missing?

The [post-scoring audit](missing.csv) found three different problems in the date-preserving view.

* **45** reference pairs could never pass the current test. The reference parser found one calendar point for 20 questions and none for 25. The questions include changes in scores, durations and date ranges. Sixteen of the 45 still have a numeric target under the expanded answer parser.
* **18** had two parseable reference dates but our parser could not match both to distinct mentions in the cited messages, even with the full text. That could reflect a parsing limitation, an implied date or a reference mismatch.
* **9** had both dates in the graph. Six dropped out of the search pool, two lost a required message during packing and one lost the needed assertion within a retained message. Recursive search lost ten at these steps.

All 132 raw matches survived splitting into assertions. The 150 questions with two parseable reference dates and the 150 numeric answers are different sets. Keep the original denominator. A date-pair diagnostic cannot establish perfect recall across all types of question.

## What happened to answers?

Right / wrong / withheld on 150 numeric questions in the recursive view. The initial experiment tried answering from the first pair with eligible time roles and both years present. One of the previous five correct original numbers lacked the mapped source match.

| First pair | Original | Corrected v1 |
| --- | ---: | ---: |
| Previous recombination | 5 / 5 / 140 | 6 / 4 / 140 |
| More combinations | 4 / 8 / 138 | 5 / 7 / 138 |
| Also reward identity evidence | 4 / 9 / 137 | 5 / 8 / 137 |
| Require identity evidence | 1 / 3 / 146 | 1 / 3 / 146 |

Only two of 10,306 proposed pairs carried the same extracted typed name, both from one question. No explicit identifier conflict fired. Most identity evidence came from words. This barely tests the value of a real project or transaction identifier.

The competing-date follow-up kept the previous answers fixed. On the 50 numeric questions whose first recursive result matched the source proxy, the previous reader got four right, one wrong and withheld 45 on original. Corrected v1 gave five right and 45 withheld. That subset was selected after scoring. We have no answer improvement to claim.

[Both views, both numeric subsets and 90-day sensitivity](scores.csv) · [Changed outcomes](changes.csv) · [Fixed-answer audit](delivered.csv)

## Fictional reports

All 20 reports at two cutoffs. Of 153 pairs among 18 direct observations, 49 describe the same vehicle. We excluded 37 pairs involving either relay.

| Proposed link | True / false at receipt | True / false after later evidence |
| --- | ---: | ---: |
| Shared color or body description | 35 / 26 | 35 / 26 |
| Possible vehicles overlap | 37 / 63 | 37 / 35 |
| Both signals | 29 / 20 | 29 / 12 |
| Same uniquely identified vehicle | 4 / 0 | 15 / 0 |

The strict rule missed 34 true pairs even after later evidence. A common vehicle still represents separate sightings. Individual correct assignments rose from 6 to 11, ambiguous fell from 10 to 5, two stayed unknown and none conflicted or were wrong. We withheld 12 then 7. Explicit or relative clocks stayed at 6 right, zero wrong and 12 withheld. All four maneuvers were recognized without false positives, with 16 withheld.

[Pair results](vehicle.csv) · [Assignment and clock checks](../temporal-elapsed/clocks.csv) · [Maneuvers](../temporal-elapsed/motion.csv)

**Next test.** Classify the question before choosing the evidence to retrieve. A change from 60% to 85% needs two observations of the same measure. A duration can be stated directly. Test those routes alongside calendar pairs and measure mistakes when the router chooses the wrong one.

[Methods, proofs and sources](methods.md)
