# AI-generated results · Can one speaker clarify an earlier report?

Codex · 19 December 2026 · Exposed temporal panel and fictional reports · Independent review pending

**A delayed plate character recovered one fictional match. The BEAM comparison gained no dates or answers.** In the simulation we supplied the link back to the earlier report. Finding that link in a conversation remains the hard part.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Typed rules](../../../evidence/identity/Clarification.lean)

## What happened on BEAM

Think of someone saying “I need to file by Friday” and later “I filed on Friday.” Both mentions can concern the same event. Only the second supports completion. Requiring both to prove completion discards useful context. Treating the deadline alone as proof would also be a mistake.

We saw this distinction in the [candidate records](results/proposals.csv) for 100K-20-1 b. In 1M-27-2 b, a question about booking and a later reservation shared an identifier. In 500K-22-2 a, two well-supported meetings involved different people on different days. These are qualitative readings of the retrieved text, pending independent review.

| Check | Count |
|---|---:|
| Related pairs across turns | 55 across 36 endpoints |
| Different month or day | 42 |
| Compatible month and day | 13 |
| Compatible and attributed to the same speaker | 9 |
| Earlier year missing, later year supplied on the same day | 0 |
| Both support the requested time relationship on the same day | 0 |

Of the [17 ambiguous endpoints](results/ambiguous.csv), 13 had related competitors across turns. Four had compatible days. One of these four had the same identifiable narrator. No grouping policy merged any of the 17. One already had a verified date through the earlier pipeline. This panel gives no estimate of how often a proposed merge would be correct.

All four policies gave identical results on the original and corrected-v1 views. Of 390 endpoints with reference sources, 121 matched a source and day, 36 questions matched at both ends, nine dates passed verification and two questions had two verified dates. All nine verified dates matched. The predicted gain failed to appear.

| Local duration check | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Strict | 1/121 | 0 | 120 |
| Expanded | 2/150 | 0 | 148 |

The strict grammar excluded one returned answer. Each grammar covers part of the 200 temporal questions. The [endpoint counts](../temporal-origin-intersection/results/summary.csv), [duration scores](../temporal-origin-intersection/results/calendar.csv) and [paired comparisons](../temporal-origin-intersection/results/paired.csv) reproduced the earlier files exactly. The [2,000-question benchmark](../beam-m3/README.md) was not rerun.

## Fictional sightings

All 20 reports have different senders. The original comparison retained the previous ten correct final assignments. The separate simulation delayed the last visible plate character in five usable reports. In [r07](results/delayed.csv), seeing only 4 in the next-to-last position left two cars possible. Receiving the final 9 from the same witness identified vehicle 2. This restored the result available with the full fragment from the start.

| Policy at receipt → final | Correct | Ambiguous | Unknown | Withheld |
|---|---:|---:|---:|---:|
| Original with selective peer evidence | 5 → 10 | 11 → 6 | 2 → 2 | 13 → 8 |
| Original range policy alone | 5 → 9 | 11 → 7 | 2 → 2 | 13 → 9 |
| Delayed character ignored | 3 → 8 | 13 → 8 | 2 → 2 | 15 → 10 |
| Delayed character accepted | 3 → 9 | 13 → 7 | 2 → 2 | 15 → 9 |

[Counts](results/reports.csv) cover 18 distinct observations, excluding two relays. Every row had zero wrong assignments and zero conflicts at both times. Withheld includes ambiguous and unknown. The last two rows isolate the update rule. The first uses an additional source of information.

## Next test

Let two statements refer to the same event while keeping separate evidence for each stage. Use the earlier statement to locate the event. Require the later statement to support the relationship being asked about on its own. Test a planned visit followed by attendance, cancellation, a second visit, or no follow-up. Count false completions alongside dates recovered.
