# AI-generated study · When should a question see more messages?

Codex · 20 December 2026 · Reused development conversations · Independent review pending

**For discussion order, show a little from many messages. For elapsed time, keep the date evidence intact.** The router increased complete source sets from 43 to 57 of 200 ordering questions while preserving calendar coverage in the date-preserving view. It added no correct checked durations. This is an offline retrieval comparison. The [full-suite grade](../beam-m3/README.md) is unchanged.

## What helped?

A request like “Walk me through how we discussed the repair” needs a sequence of messages. A question like “How many days between booking and pickup?” needs two particular events. The question alone chose the search strategy. We changed the allocation of the same 16,000 characters.

| Date-preserving search | Ordering groups / 2,745 | Complete sets / 200 | Calendar pairs / 195 |
| --- | ---: | ---: | ---: |
| Prior packing | 1,142 | 43 | 116 |
| More messages on every question | 1,358 | 57 | 55 |
| More messages only for sequence questions | 1,358 | 57 | 116 |

Routing gained 14 complete sets with zero losses, paired 95% interval +3.5 to +11 percentage points. In the recursive view, complete sets rose from 41 to 55 and calendar pairs stayed at 115. A set is complete when every required group has a represented source. It can still lack the important words or have the events in the wrong order.

The rule marked all 200 ordering questions and 34 other prompts as sequence requests. These include eight information extraction and eight multi-session questions. Across the 1,444 questions with unique user citations, all cited turns appeared for 1,090 before and 1,101 after routing. Recursive coverage rose from 1,125 to 1,140. This stricter all-turn measure requires every cited turn, including alternative sources.

[Routing counts](distribution.csv) · [All ten abilities](reserve/suite.csv) · [Paired comparisons](reserve/paired.csv) · [Recursive view](recursive/summary.csv)

## How much can we compress?

Exploratory comparison in the date-preserving view. The last two columns count groups where a cited excerpt also shared one or two different word stems with its rubric description. Only 108 questions with 783 positionally aligned groups support these checks. Neither check establishes meaning.

| Maximum messages and excerpt method | Complete / 200 | One word / 783 | Two words / 783 |
| --- | ---: | ---: | ---: |
| Previous packing, 192 | 43 | 357 | 269 |
| Routed, 192 | 57 | 388 | 253 |
| Routed, 384 | 88 | 386 | 172 |
| Compact source address, 192 | 57 | 398 | 273 |
| Compact address and distinctive words, 192 | 57 | 395 | **280** |
| Same, 288 | 71 | 421 | 262 |
| Same, 384 | **88** | **422** | 255 |

Under the original 192-message pool, the compact method preserved more detail on both word checks than the prior packing. At 384, the stronger check fell below the prior 269 even though more sets were complete. Keep 192 as the comparison for an answer test. On the first routed pass, all 40 ordering questions in the shortest conversations had complete source sets, compared with one of 20 in the longest group. These counts describe questions, two per conversation.

[Matched pool sizes](strength.csv) · [Per-question comparisons](projected.csv) · [Standard addresses](extended.csv) · [Original per-question results](reserve/orders.csv)

## What failed?

Our duration rules recognized ten source quantities across the graphs. Only five date-preserving questions saw any of them. None yielded an answer through the direct quantity rule. The primary numeric prediction failed.

Right / wrong / withheld on 150 numeric temporal questions. The first row uses the previous checked reader with routing. The rest use the first candidate from [deferred date selection](../temporal-activity-instance/README.md), without the role checks.

| Date-preserving view | Original | Corrected v1 |
| --- | ---: | ---: |
| Checked reader with routing | 4 / 4 / 142 | 5 / 3 / 142 |
| Two explicit years | 21 / 37 / 92 | 23 / 35 / 92 |
| Allow an assumed 90-day window | 54 / 66 / 30 | 56 / 64 / 30 |
| Assume the same year when missing | 59 / 80 / 11 | 61 / 78 / 11 |

Only two of the 19 prompts classified as differences contained exactly two comparable quantities under our parser. One requested a problem count but supplied two percentages. The first pass subtracted the percentages. Requiring the requested unit withheld that result and retained the correct one-hour difference on the other question in both versions. This small test concerns arithmetic on question text and cannot verify history.

[Numeric results including 121-label sensitivity](numeric.csv) · [Answer decisions](answers.csv) · [Unit checks](unit-check.csv)

## Fictional reports

Which sighting happened first? Across 20 invented reports we compared all 153 pairs of 18 firsthand observations. We excluded 37 pairs involving relays. The results were identical at receipt and final review.

| Clock rule | Correct | Wrong | Withheld |
| --- | ---: | ---: | ---: |
| Use message receipt order for sightings | 110 | 43 | 0 |
| Explicit or relative time only | 15 | 0 | 138 |
| Also assume a 12-hour reporting window | 105 | 0 | 48 |
| Also treat approximate times as exact | 133 | 3 | 17 |
| Instead allow ±1 or ±2 minutes | 132 | 0 | 21 |
| Allow ±5 minutes | 129 | 0 | 24 |

A report saying “around 9:06” could mean 9:04 through 9:08 under the two-minute assumption. We can place it before a 9:15 sighting but withhold against 9:05. The 12-hour window and tolerance are assumptions. The 153 pairs share observations from one invented incident. They cannot establish a real-world error rate.

Correct vehicle assignments rose from 6 to 11 between receipt and final review. Ambiguous assignments fell from 10 to 5 and two stayed unknown. No conflicts or errors occurred. We withheld 12 then 7. All four maneuvers remained recognized, with zero false positives and 16 withheld. All 20 reports survived the source-address round trip.

[Clock order](clock-order.csv) · [Uncertainty](sensitivity.csv) · [Source retention](intact.csv) · [Unchanged identities](../temporal-elapsed/clocks.csv) · [Movement](../temporal-elapsed/motion.csv)

**Next test.** Use the short excerpts as pointers. Reopen source assertions for likely events within the same total budget and check whether the reader recovers the correct action and order. Separately audit why quantity extraction admitted so few measurements.

[Methods, sources and proof limits](methods.md)
