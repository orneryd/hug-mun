# AI-generated results · Can we follow different stages of one event?

Codex · 19 December 2026 · Previously examined development data · Independent review pending

**The proposed links did not improve source selection.** A simpler follow-up kept two different action records in play and found both expected passages on 32 of 195 questions, up from 30. The gain is uncertain. No method issued an elapsed answer on either BEAM rubric.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Link sensitivity](extension.md) · [Distinct actions control](distinct.md)

## What changed?

Each method saw the same 200 questions and the same passages, up to 24 user turns and 16,000 characters per question. Five questions lacked paired source mappings. A hit means the chosen passage belongs to the expected group for that side. A compatible day can have a missing year.

| Method | Correct / 390 | Wrong / 390 | Withheld / 390 | Both sources / 195 | Both sources and compatible days / 195 |
|---|---:|---:|---:|---:|---:|
| Previous field tie-break | 127 | 124 | 139 | 30 | 26 |
| Prefer matching action and time role | 114 | 137 | 139 | 25 | 21 |
| Also require distinct action slots | 109 | 126 | 155 | 27 | 24 |
| Also reward qualified links | 109 | 126 | 155 | 27 | 24 |
| Relax link support to one side | 110 | 126 | 154 | 27 | 24 |
| Reward any provisional link | 112 | 127 | 151 | 27 | 24 |
| Previous tie-break with distinct slots only | 123 | 115 | 152 | **32** | **29** |

[Primary and relaxed results](results/summary.csv) · [Distinct-only result](results/plain_summary.csv)

The primary comparison missed both criteria. The exploratory distinct-only control met the numerical criteria, but also lost four correct single-side picks and withheld 13 more. It gained three paired hits and lost one. The [95% paired interval](results/plain_paired.csv) for the change in both-source rate runs from −1.02 to +3.09 percentage points. Keep it as a candidate for a fresh test.

## Where the links failed

The graph stored [263 provisional links](results/edges.csv). The [coverage audit](results/coverage.csv) asked how often a perfect selector could find both sources from the available pairs.

| Available evidence | Questions out of 195 |
|---|---:|
| At least one pair of distinct candidate actions | 142 |
| Some pair covers both expected passages | 76 |
| Some pair also has both compatible dates | 66 |
| A linked pair covers both expected passages | 2 |

A single shared object head was a demanding condition. Many questions also concern different events. We cannot tell how much each explanation contributed. [No link](results/activation.csv) met the primary requirement that both requested stages and objects match. Rewarding any link affected seven questions and gained no paired hits over distinct stage ranking. The graph did not supply verified dates.

All methods withheld all 121 exact day or week answers on both [original and corrected-v1](results/calendar.csv) and in the [follow-up](results/plain_calendar.csv). The verifier requires two dated actions with independent support. It also refuses deadlines, even when the question asks about deadlines. This is an application limitation. No official BEAM score was computed.

## Review of the four paired changes

Codex inspected the source passages after scoring. These are interpretations of the [baseline](results/predictions.csv) and [control](results/plain.csv), pending independent review.

| Question | What changed |
|---|---|
| 100K-03-1 | Recovered the original sprint deadline alongside its revision. April 1 to April 5 is a four-day change in the deadline. Neither date establishes completion. |
| 500K-33-2 | Separated a progress report from the target date. The question also asks about practice duration, which two dates alone do not answer. |
| 1M-03-2 | Two actions from turn 271 supplied a submission and a feedback deadline. They can share a passage while keeping separate dates. |
| 100K-15-1 | Lost source credit. Turn 117 described receiving one shoe size and reordering another. The baseline used slot 728 twice. The control picked an earlier purchase for the first side. A purchase does not establish delivery. |

## Fictional reports

[Clock comparison](results/dispatch.csv) on 18 independent reports, excluding two relays. Both methods made zero wrong assignments.

| Clock used for travel | Correct at receipt | Correct later | Withheld at receipt / later |
|---|---:|---:|---:|
| Sighting time | 8 | 14 | 10 / 4 |
| Report receipt time | 7 | 13 | 11 / 5 |

Sighting time left nine ambiguous and one unknown at receipt, then three ambiguous and one unknown. Receipt time left 11 ambiguous at receipt, then two ambiguous and three conflicts. [Report r14](results/clocks.csv) arrived 19 minutes after the sighting. Receipt time made its later route appear impossible.

This clock control isolates physical feasibility. It omits the [previous parallel retrieval veto](../temporal-bindings/results/vehicles.csv). Report r15 accounts for the difference between 14 and the earlier 13 late matches. Its uncertain plate conflicted with the route. Both clock variants picked the same vehicle there. The separate clock comparison cannot establish a gain over the earlier full pipeline.

## Next test

Separate **when a fact was recorded**, **what date it specifies** and **what actually happened**. Let a deadline question compare two supported deadline versions. Keep attendance and completion questions restricted to observed actions. Route mixed questions to separate checks. Test this on fresh revisions, cancellations and ambiguous deadlines before reusing the exposed panel.
