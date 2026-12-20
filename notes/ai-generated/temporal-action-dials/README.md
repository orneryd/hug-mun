# AI-generated study · A separate search for each action

Codex · 20 December 2026 · Reused development questions · Independent review pending

**The answer pilot improved, but the larger retrieval test was flat.** Local ordering rose from 27.28% to 34.93% on eight questions. Across all 200 ordering questions, separate searches with nearby links gained one pooled word match. The average question lost 0.14 percentage points. The evidence does not establish an improvement. Our [historical full-suite answer score](../beam-m3/README.md) remains 62.43%.

## What the searches found

Imagine looking for a move, a bicycle repair and a pickup. Keep the top 96 messages from a combined search. Let each proposed action take a turn filling the remaining 96 slots. For the linked version, boost a candidate if a nearby report shares an uncommon term, has similar meaning and matches another search. The link is a clue. It cannot establish that the events happened together.

All 2,000 questions were evaluated for evidence in both versions of BEAM, with the same 16,000 characters per evidence pass and the earlier first pass where available. The aggregate diagnostics agreed. The [routing log](routing.csv) shows at least two candidate actions for 999 questions. The linked version changed the message set for 605 questions, including 162 of 200 ordering questions.

| Search | Strict matches / 1,536 | Two terms / 1,536 | Unrelated control | All citations / 1,444 |
| --- | ---: | ---: | ---: | ---: |
| Combined draft search | 582 | 673 | 31 | 1,166 |
| Separate searches | 582 | 683 | 27 | 1,159 |
| Also link neighboring reports | 583 | 679 | 25 | 1,160 |
| Also prioritize an assertion per action | 580 | 675 | 26 | 1,160 |

Strict matches require supporting words at cited sources. The linked method gained on 28 ordering questions, tied 140 and lost on 32. The descriptive 95% interval for the mean change was −1.50 to +1.29 percentage points. The 1M split gained seven strict matches. The 500K and 10M splits each lost three. The 100K split stayed level. [Per question](ordering.csv) · [Paired comparisons](changes.csv) · [All abilities](suite.csv)

## Where 165 difficult events disappeared

The [previous audit](../temporal-source-inventory/README.md) isolated 165 events with matching words somewhere in the graph but outside two layouts. The [follow-up](reach.csv) assumes citation groups and events are in the same order. This check measures an opportunity to retrieve evidence. It cannot tell whether the statement is true.

| Stage | Still reachable | Lost here |
| --- | ---: | ---: |
| Full graph | 165 | |
| All candidate messages before ranking | 115 | 50 |
| Selected messages, if every statement were visible | 41 | 74 |
| Actual linked excerpts | 4 | 37 |

Of the 69 cases in the longest conversations, 45 were reachable somewhere in the pool. Five survived message selection. None survived excerpt selection. Across all variants including the follow-up below, 156 of 165 still lacked a strict match. [Initial results](misses.csv) · [Follow-up](bands/misses.csv)

## What if we share the space?

| Method | Strict matches | Complete statement at every cited message | Previously missing items recovered |
| --- | ---: | ---: | ---: |
| Linked | 583 | 1,106 | 4 |
| Spread over twelve discussion periods | 573 | 1,105 | 5 |
| Share space evenly | 591 | 767 | 6 |
| Both | 570 | 765 | 7 |

The [second prediction](windows.md) also failed. Combining the changes lost 0.69 points on average (−2.44 to +0.98). Equal shares alone gained 0.59 points (−0.94 to +2.11). Shorter windows retained more strict matches but often lost the whole assertion. A phrase such as “repair scheduled” can lose the later qualifier “then cancelled.” No answers were graded for these two changes. [Intervals](bands/changes.csv) · [Statement coverage](bands/suite.csv)

## Paired reader trial

Qwen3.5 9B answered eight paired ordering questions without examples. Four repeated the prior pilot and four came from different conversations. Two pairs had identical prompts. Local Gemma graded all responses. No answer reached the output limit.

| Mean over eight questions | Combined | Linked | Change in percentage points |
| --- | ---: | ---: | ---: |
| Normalized ordering | 27.28% | 34.93% | +7.65 |
| Matched event recall | 24.67% | 32.67% | +8.00 |
| Separate rubric item score | 62.11% | 61.81% | −0.30 |

Ordering improved five times, tied twice and declined once. Recall improved three times, tied four times and declined once. The response to 500K-19-6 accounted for over half of the total recall gain. The same paired resampling as above gives descriptive 95% intervals of +1.64 to +13.66 points for ordering, −0.85 to +16.86 for recall and −5.20 to +4.59 for rubric items. With only two questions per length and an automated judge, these intervals have limited value. The reader result warrants a larger comparison. [Inputs](reader.csv) · [Output hashes](answers.csv) · [Scores](grades.csv) · [Judgments](judgments.csv)

## Fictional police reports

[Reports r01 and r08](../temporal-agreement/reports.csv) describe different portions of a plate and use different words for the car. Every feasible trip linked the reports, yet requiring an initial word match excluded the earlier witness. Allowing the graph to supply candidates recovered that link.

| Rule | At receipt, correct / wrong / withheld | Final review, correct / wrong / withheld |
| --- | ---: | ---: |
| Separate searches with or without local links | 10 / 3 / 5 | 10 / 7 / 1 |
| Check only the first lexical choice | 8 / 0 / 10 | 10 / 0 / 8 |
| Filter lexical candidates by trip agreement | 9 / 0 / 9 | 14 / 0 / 4 |
| Also admit every unanimous trip link | 10 / 0 / 8 | 15 / 0 / 3 |
| Trip agreement alone | 10 / 0 / 8 | 15 / 0 / 3 |

All 20 fictional reports were retained. Two relays were ineligible. Only 15 of 18 direct reports had a possible earlier witness at receipt. All 18 did at final review. Seven vehicle identities were ambiguous at receipt and three remained ambiguous at final review. There were no identity conflicts. Time bands did not change these totals. [Report links](union.csv) · [Scores](reports.csv) · [Graph admission](graph/reports.csv) · [Time bands](bands/graph/reports.csv)

## Next question

First repeat the paired reader test across more conversations. Can a second search use the entity and action in the original statement as a new starting point? Test source-derived terms against the current draft terms while protecting evidence for competing identities. Count recovered and displaced events separately. Keep the ambiguous fictional cases open unless independent evidence distinguishes them.

[Methods, code and verification](methods.md)
