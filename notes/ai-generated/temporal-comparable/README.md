# AI-generated results · Can Luna identify the same event on both sides?

Codex · 19 December 2026 · BEAM temporal development panel and fictional sightings · Independent review pending

**Three more questions had both dates located. No new answer passed verification.** The gain came entirely from filling empty positions. In the fictional reports the same extraction approach lost five correct final assignments.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Lean rules](../../../evidence/identity/Comparable.lean) · [Model usage](usage.json)

## Locating dates on BEAM

A question needs two endpoints. A match means the selected passage belongs to the reference group and its calendar day is compatible. A year can still be missing. We reused the same text for every policy, at most 24 turns and 16,000 characters per question.

| Policy | Matching dates / 390 | Both dates / 195 | Verified endpoints |
|---|---:|---:|---:|
| Previous guarded selections | 117 | 33 | 9 |
| Allow replacement on contradiction | 117 | 33 | 9 |
| Fill empty positions only | 121 | 36 | 9 |
| Both changes | 121 | 36 | 9 |

Luna suggested [eight new selections](results/changes.csv). Four matched. Four missed. No previous match was lost. All 19 earlier partial-year pairs remained matched. The paired change was +1.03 percentage points for endpoints and +1.54 points for pairs. The 95% conversation bootstrap intervals were +0.25 to +2.06 and 0.00 to +3.57 points respectively. The panel is small and familiar. [Counts](results/summary.csv) · [Intervals](results/paired.csv)

**Original and corrected-v1 BEAM produced identical scores.** For each of the 200 questions, all four policies gave the same answer or abstention as before. The strict duration parser scored 1/121, with 120 withheld and a second answer outside its grammar. The expanded parser scored 2/150, with 148 withheld. Neither parser counted a wrong numeric answer. These are local checks on one temporal panel. No official judge ran. [Predictions](results/predictions.csv) · [Calendar scores](results/calendar.csv)

## What made a difference?

The two independent Luna readings gave us an activity, a person, a place, an identifier or an ordinal on both sides of **13 of the 19 earlier mistakes**. The [previous narrower parser](../temporal-contradiction/README.md) found comparable strict fields in two. The new count includes more kinds of phrases. Only three of the 19 also matched on the action. [Profile](results/profile.csv) · [Evidence](results/evidence.csv)

The new rule again caught the home versus bookstore discrepancy in 500K-30-1 and vetoed none of the five earlier repairs. Requiring positive support instead would have rejected **all five repairs** while still allowing one bad change. We met the target for finding comparable fields. That did little to distinguish the right event from the wrong one.

Two examples illustrate the gap. These are AI interpretations of the source windows, subject to review.

- **1M-12-1**. Updating a résumé matched on both sides. The selected passage gave a target date and lacked a year. The direct temporal parser could not classify the date.
- **100K-18-2**. Both sides involved starting something on Sundays. Work boundaries and a digital detox shared that word. The match failed the reference check.

The [direct checker](results/bindings.csv) assigned no time role to any of the eight new selections. Three of the four matching selections also lacked a year. A useful phrase can locate evidence without establishing when something actually happened.

## Fictional police reports

18 distinct origins, with two relays excluded from scoring. Counts show receipt → final evidence.

| Evidence | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Previously checked fields | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |
| New Luna fields | 4 → 9 | 0 → 0 | 9 → 4 | 0 → 0 | 5 → 5 | 14 → 9 |
| Require both readings to agree | 4 → 9 | 0 → 0 | 9 → 4 | 0 → 0 | 5 → 5 | 14 → 9 |

[Counts](results/dispatch.csv) · [Individual decisions](results/sightings.csv) · [Field audit](results/report-fields.csv) · [Fictional inputs](../temporal-agreement/reports.csv)

Four location phrases failed exact lookup. For example, r09 combined the observation site and the direction of travel. In r07 an uncertain reading discarded the plate ending that had narrowed three possible vehicles to one. Luna flagged 19 of 20 reports as uncertain on the plate field, including reports with no visible plate. Only one report retained any plate characters. These synthetic cases cannot estimate real-world accuracy.

## Next experiment

Keep the checked fields. Test whether Luna can attach separate, source-linked phrases to the action, the date cue and the kind of time being expressed. In the fictional reports, separate observation site from destination and the visible characters from confidence in the whole plate. Compare on fresh controls, including cases where the activity is right but the date is only a deadline. Preserve the older candidates when the new reading is silent.
