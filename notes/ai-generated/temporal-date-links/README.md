# AI-generated study · Which date belongs to which action?

Codex · 19 December 2026 · Reused development data · Independent review pending

**Keep the date links for retrieval. Keep the existing rule for checked answers.** With at most two candidate pairs per question, source matches rose from 53 to 60 of 195. Only 18 of the 60 had both years explicit. The new checks produced no extra correct answers. The [full-suite score](../beam-m3/README.md) is unchanged.

## Why this matters

One BEAM statement described an action on March 16, 2024 and a deadline on March 18. The first search result for the deadline pointed to March 1, 2024 in another statement. That gave a wrong 15-day answer. Qwen had selected the same statement twice. Following different date links within it found the right two calendar days. Two days is the expected difference **if both dates belong to the same year**. We kept that assumption out of the checked answer. [Case 1M-03-2](joint/answers.csv)

## How much evidence came back?

Among the [20 questions](twenty.csv) that lost all qualifying pairs under the single-date restriction, 19 still had a pair in the recursive evidence window. Sixteen retained both statements in the shortlists. The first choices could recover nine and the local rule recovered six. Qwen could recover six and recovered three. These stages use different statements for the two endpoints.

| One proposal per question | First ranked / 195 | Qwen / 195 |
| --- | ---: | ---: |
| One date per statement | 48 | 31 |
| Always pick the first date | 54 | 34 |
| Choose by local action and time role | 54 | 34 |
| Also allow distinct links in one statement | 54 | 35 |

Both search views gave these totals. A pair matches when both dates are compatible with the references and occur in the cited messages. That can still match the wrong event. The local rule gained six and lost zero versus the first ranked baseline, paired 95% interval +1.02 to +5.67 percentage points. The prediction that it would also beat choosing the first date failed. [Comparisons](sources.csv) · [Per-question results](hits.csv)

In the [exploratory check](joint/sources.csv), rejecting open disagreement kept 52 matches for the first reader and 34 for Qwen. Giving priority to a shared statement with complementary links gained 1M-03-2 and displaced 1M-22-2 in the recursive view. The totals stayed the same.

## Retain alternatives separately

| Recursive view, up to two pairs | Pairs retained | Questions with two options | Any match / 195 | Match with both years |
| --- | ---: | ---: | ---: | ---: |
| One date only | 163 | 28 | 53 | 17 |
| Separate date links | 184 | 32 | 60 | 18 |
| Prefer shared statement for second slot | 186 | 34 | 60 | 18 |

Of the 60 matches, 59 used separate statements and one used two links in one statement. Both views gained seven and lost zero with the same cap, paired 95% interval +1.52 to +6.25 points. The new method retained more candidates, which could explain the gain. The [older joint reader](../temporal-assertion-choice/README.md) also had 60 matches under different conditions. This does not establish a new best score.

We reconstructed all 2,000 contexts per view. At least one multi-date statement appeared in 876 recursive windows and 906 date-preserving windows. Each matched the frozen text hash and stayed within 16,000 characters. This is an input audit across ten abilities. Only temporal questions received answer checks. [Windows](windows.csv) · [Coverage](coverage.csv) · [Pair hits](alternatives.csv)

## Did the answers improve?

Checked answers on 150 numeric questions in the recursive view, with right / wrong / withheld counts.

| Reader | Original | Corrected v1 |
| --- | ---: | ---: |
| First ranked, single date | 4 / 4 / 142 | 5 / 3 / 142 |
| First ranked, local links | 4 / 5 / 141 | 5 / 4 / 141 |
| First ranked, disagreement veto | 4 / 4 / 142 | 5 / 3 / 142 |
| Qwen, single date or local links | 3 / 2 / 145 | 4 / 1 / 145 |

The veto prevented the new error. Sharing a statement kept those checked scores. Assuming a common year in the shared-statement arm gave Qwen 31 right and 24 wrong on original, 33 right and 22 wrong on corrected v1. That is a sensitivity test. [All scores](scores.csv) · [Exploratory scores](joint/scores.csv) · [Changes](joint/changes.csv)

## Fictional reports

The first clock rule let unrelated uncertainty about a plate, color or maneuver affect the sighting time. Explicit readings fell from six correct to five and bounded readings from 15 to 11 of 18 direct reports. Limiting caution to the sentence and action restored all earlier results. There were no incorrect or conflicting clocks. Both relays stayed excluded. The actual 20 reports contain no competing clocks within a report. Only [synthetic tests](../../../scripts/ledger-first/test_date_links.py) exercised that case.

| Repaired rule | At receipt | With later evidence |
| --- | ---: | ---: |
| Vehicles correct / wrong / withheld | 6 / 0 / 12 | 11 / 0 / 7 |
| Ambiguous / unknown / conflicts | 10 / 2 / 0 | 5 / 2 / 0 |
| Vehicle and bounded time both correct | 5 / 18 | 9 / 18 |
| Direct maneuvers recovered / false positives | 4 / 0 | 4 / 0 |

Movement withheld on 16 of 20 at both cutoffs. Bounded times assume the preceding 12 hours. [Initial clocks](clocks.csv) · [Repaired clocks](joint/clocks.csv) · [Movement](joint/movement.csv)

**Next test.** Among 60 matched questions, 42 lacked a matching pair with both years. Test whether an explicit common reporting period, relative offset or event-specific duration can constrain the difference across all plausible years. Include year boundaries and leap days. Keep unknown absolute years unknown.

[Methods, source links, proofs and replay](methods.md)
