# AI-generated results · Which part of a sentence is uncertain?

Codex · 19 December 2026 · Exposed BEAM temporal panel and fictional sightings · Independent review pending

**We recovered three relationships that matched the requested role, source and day. No additional answer passed verification.** Two dates still lacked a year. The third was already verified through a different check. The new model pass also discarded useful locations in the fictional reports.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Lean rules](../../../evidence/identity/QualifierScope.lean) · [Usage](usage.json)

## What changed

Consider a [constructed example](controls.csv). “Mara repaired the bike on Monday, but she might sell it next week.”

```text
Mara and the bike
├─ Repaired on Monday       Stated
└─ Might sell next week     Uncertain
   └─ “might” modifies the sale
```

A broad check let uncertainty about the sale veto the repair. Separating the assertions raised [accepted repairs](results/controls.csv) from 3/10 to 9/10. Each method rejected all ten negative examples. The new checks still rejected a repair followed by uncertainty about the seat color. These are small constructed tests with supplied candidate claims.

## What carried over to BEAM

Each method saw the same passages for 200 questions, up to 24 turns and 16,000 characters per question. A question has two endpoints. We could compare 390 endpoints against reference sources and dates. A missing year can still earn a day match.

| Source check | Recovered requested relationships among 102 blocked | Also matched source and day | Requested relationships across 390 | Also matched source and day |
|---|---:|---:|---:|---:|
| Previous | 0 | 0 | 10 | 5 |
| Assertion boundaries | 5 | 3 | 15 | 8 |
| Luna with boundary checks | 4 | 3 | 13 | 8 |
| Require both | 4 | 3 | 13 | 8 |

The new Luna pass contributed **zero additional reference matches** over boundaries alone. The combined rule admitted one unmatched occurrence in the 102. Across all 390, it gained five source relationships and lost five, including two reference-compatible dates for other roles. The change in requested relationships with compatible dates was +3/390, or +0.77 percentage points. The paired 95% bootstrap interval ran from 0.00 to +1.79 points. [Counts and intervals](results/comparison.csv) · [Individual changes](results/changes.csv)

Only 41 of the 102 selected positions matched the reference source and day to begin with. The [exploratory audit](results/stages.csv) found 79 still blocked by local wording or boundaries, six by action mismatch, twelve by the time connector or role and one by Luna. Four passed. All four came from the group previously blocked by wording. None came from the 21 trailing questions.

For example, a risk assessment was followed by a question about its meaning. The assessment date survived once we separated the question. A separate example described meeting someone at a conference whose name included a year. The date itself lacked a year. A conference title alone was insufficient to assign it. A third case described a discussion that was already verified. These are post-score readings of [500K-21-2a, 1M-12-1a and 1M-25-2b](results/changes.csv).

## Answers

Each method retained [9 verified endpoints and 2 complete pairs](results/summary.csv). All nine agreed with the reference source and day. The same two numeric answers emerged from all 200 questions.

| Local duration scoring | Original | Corrected-v1 | Wrong per version | Withheld within grammar |
|---|---:|---:|---:|---:|
| Strict | 1/121 | 1/121 | 0 | 120 |
| Expanded | 2/150 | 2/150 | 0 | 148 |

One answer fell outside the strict grammar. [Duration results](results/calendar.csv) · [Paired verification changes](results/paired.csv). This local check covers the temporal panel only. No official BEAM judge ran.

## Fictional police reports

18 distinct origins, two relays excluded. Receipt → final evidence. Each method retained the checked observation clock and the same three possible vehicles.

| Location and plate evidence | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Checked | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |
| Previous literal filter alone | 6 → 11 | 0 → 0 | 9 → 4 | 0 → 0 | 3 → 3 | 12 → 7 |
| Add scope filter to literal filter | 3 → 6 | 0 → 0 | 6 → 3 | 0 → 0 | 9 → 9 | 15 → 12 |
| Supplement checked fields with scoped readings | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |

The scope filter lost six sites. For example, [r01](../temporal-agreement/reports.csv) located the vehicle near Birch. Luna marked the site unknown. The checked route retained Birch and the visible plate prefix. Supplementation left every previous assignment unchanged. [Previous counts](../temporal-claim-links/fragment/dispatch.csv) · [New counts](results/dispatch.csv) · [Field readings](results/fields.csv) · [Differences](results/sighting-changes.csv)

## Next test

Separate **what the source says** from **how precise it is**. Preserve “near Birch” as a named place plus a proximity relation. Store a year in a conference name as a candidate attached to that conference. Test whether another assertion connects the occurrence to the same edition before filling the year. Include recurring events, title years that differ from occurrence years and conflicting sources.

The [exploratory year audit](results/year-leads.csv) found 23 positions where a missing year was the first remaining obstacle. Only one had a nearby year token. Two others had a date with the same month and day in another turn. None of those clues establish identity by themselves. [Identity checks](results/reasons.csv) stopped 180 selected positions earlier, including 72 reference matches. Broader gains will require resolving more of those identities.
