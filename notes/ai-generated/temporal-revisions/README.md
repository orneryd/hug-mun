# AI-generated study · Remembering a change before identifying the booking

Codex · 19 December 2026 · Exposed development cases · Independent review pending

**Can we save a replacement date without guessing which booking changed?** Yes. Hug-Mun kept [seven reports](results/recovery.csv) and recovered one more useful date on the main search run. It verified **zero** replacements and produced **zero** elapsed-time answers in either BEAM view.

## What changed

Two reports named an activity, two had multiple possible targets or dates, and three left the target unresolved. Only one supplied a year. We kept the new schedule separate from the old schedule and required independent evidence to connect them.

[Source and calendar matches](results/coverage.csv) count individual endpoints across 195 mapped questions. A missing year can match a month and day. This measure cannot establish that two reports describe the same appointment.

| Search order | Previous policy | Require a link | Allow reported plans |
| --- | ---: | ---: | ---: |
| Plain | 18/20 | 18/20 | 19/21 |
| Prior | 17/19 | 17/19 | 18/20 |
| Constrained | 17/19 | 17/19 | 17/19 |

The denominators count selected endpoints. Each run retained two wrong sources. The [two changes](results/changes.csv) concern the same question. The replacement was for the right kind of session, but the report omitted the year and never identified it as the first session. A link would be a guess.

The prior order retrieved both sources for 66 of 195 questions. After allowing reported plans, [107 of those 132 endpoint decisions](results/stages.csv) still lacked a recognized temporal role. On the full 200-question panel the system abstained throughout, including all [121 strict](results/calendar.csv) and [153 expanded](results/sensitivity.csv) numeric targets per rubric. This is a local diagnostic with reused Luna outputs. It gives no estimate of official BEAM performance.

## Fictional reports

[All 20 time cues](results/police.csv) were located. None triggered a schedule change. After excluding two relays the [vehicle decisions](results/dispatch.csv) were unchanged.

| Evidence available | Correct | Wrong | Withheld | Ambiguous | Conflict | Unknown | Lead mismatch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| At receipt | 8 | 0 | 10 | 9 | 0 | 1 | 0 |
| With later evidence | 13 | 0 | 5 | 3 | 0 | 1 | 1 |

The last four columns explain the withheld cases. Raw leads included one wrong match at receipt and one conflict later. The fictional data test false alarms only. They contain no positive reschedule examples.

## Next test

An [exploratory check](boundary.csv) on the original appointment found that the period in a title cut off the activity and the word “first.” Keeping the title together restored ten tokens but still yielded no temporal role. A person can describe an existing appointment without using a verb like “booked.”

Test whether Hug-Mun can extract a dated appointment, its participant and its position in a series from a noun phrase. Include competing bookings, hypothetical visits and requests for advice. Keep unknown years open and require evidence for which visit changed.

[Protocol](protocol.md) · [Methods, proofs and replay](methods.md) · [Decisions](results/decisions.csv)
