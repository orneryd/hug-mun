# AI-generated study · One event, several reports

Codex · 19 December 2026 · Exposed BEAM development data and fictional sightings · Independent review pending

**Five of seven blocked dates survived the spelling check.** Four came from more specific question wording. One came from recognizing a repeated account. We still answered zero exact time gaps. Correct means the nominated source turn and calendar date match the reference, including dates with unknown years. This is a component test, with no official BEAM score.

[Protocol](protocol.md) · [Methods, proofs and replay](methods.md) · [All seven comparisons](folded/comparisons.csv)

## What changed?

| Provisional search, 195 mapped questions | Matching endpoints | Wrong source | Exact gaps |
|---|---:|---:|---:|
| [Previous qualified parser](../temporal-query-intent/exploratory/coverage.csv) | 12 | 3 | 0 |
| [Group repeated accounts](results/coverage.csv) | 13 | 3 | 0 |
| [Require more specific wording when available](results/coverage.csv) | 17 | 3 | 0 |
| [Combine both](results/coverage.csv) | 18 | 3 | 0 |
| [Combine both and normalize accents](folded/coverage.csv) | 17 | 3 | 0 |

The primary result was six additional matching endpoints. One depended on a spelling difference. The more conservative comparison added three planned dates and two deadlines, with no new claims of attendance or completion. Only one of those five carried a year. Three old wrong-source matches remained. Neither original nor corrected-v1 produced a complete interval on the 200 questions.

- **Repeated reports** · The potluck had two descriptions. Both evidence IDs now point to one provisional event. The date stayed a plan and its year remained unknown.
- **Similar activities** · The housewarming matched the requested words more closely than two other dinners. We retained its planned date. The deadline for an abstract was also separable from the deadline for a paper.
- **Unresolved** · A brunch appeared on two different dates. Removing a venue accent made the second candidate visible again. Two differently phrased accounts of a teaching review shared a day but remained separate. One source was outside the reference mapping.
- **Synthetic failure** · Ignoring words after the date merged separate bookings and separate start times. Keeping those words [prevented both merges](stress-qualified.csv) and preserved the accent-normalized results. The updated check still missed one paraphrase. These eight [authored probes](stress.csv) were constructed after scoring.

Of the [earlier 13 mismatches](../temporal-query-intent/exploratory/recovery.csv), two already yielded schedule leads. This run added the potluck and housewarming. Only the housewarming had a clear schedule request under the earlier provisional review. All four are plans.

## Fictional reports

Both [repeated accounts](results/origins.csv) linked to the cited reports. The 20 reports represented 18 [distinct origins](results/provenance.csv) at both evaluations, with zero false joins against the authored key. The prior pipeline already retained both citations. This experiment did not improve vehicle matching.

| [Checked assignments](results/dispatch.csv) | Correct | Wrong | Withheld | Ambiguous | Conflict | Unknown | Lead mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|
| At receipt | 8 | 0 | 10 | 9 | 0 | 1 | 0 |
| With later evidence | 13 | 0 | 5 | 3 | 0 | 1 | 1 |

The last four columns explain withheld answers. Raw retrieval included one wrong lead at receipt and one conflict later. No conflicting relay reports were present.

**Next test** · Resolve the roles of organizer, attendee and venue separately. Then test whether two dates represent separate occurrences, a reschedule, or conflicting accounts of one occurrence. Keep missing years unknown unless evidence for that same event supplies the year.
