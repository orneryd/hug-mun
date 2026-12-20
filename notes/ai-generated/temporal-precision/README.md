# AI-generated results · Does a vague detail erase an event?

Codex · 19 December 2026 · Exposed BEAM temporal panel and fictional reports · Independent review pending

**Separating occurrence from precision retained six more candidate events on BEAM. No additional date or answer passed verification.** The clearest benefit appeared in a separate fictional stress test. Preserving nearby locations stopped three wrong vehicle assignments, at the cost of more unresolved cases.

[Plan](protocol.md) · [Methods and replay](methods.md) · [Ten Lean theorems](../../../evidence/identity/EventPrecision.lean)

## A small example

“Mara repaired the bicycle near Birch around Monday.”

| Question | Supported by the statement |
|---|---|
| Did the repair happen? | The speaker says it did. |
| Was it exactly Monday? | Unknown. Keep Monday as an approximate reference. |
| Was it at Birch? | Unknown. Preserve the proximity relationship. |

An event can stay available for retrieval even when a precise interval calculation would be unjustified. By contrast, “Mara might have repaired the bicycle” leaves occurrence open.

## BEAM

The same 200 questions saw the same ordered passages, capped at 24 turns and 16,000 characters each. We scored 390 mapped endpoints for evidence and all 200 questions for duration.

| Check on the selected passage | Previous combined | Separate fields with cached Luna |
|---|---:|---:|
| Occurrence candidate | 14 | 20 |
| Candidate on reference source and compatible day | 8 | 12 |
| Occurrence with full date on reference source and day | 4 | 4 |
| Requested relationship on reference source and day, all roles | 8 | 8 |
| Verified dates, all roles | 9 | 9 |
| Questions with both dates verified | 2 | 2 |

Seven gains and one loss gave a net increase of 1.54 percentage points in candidate coverage. The paired 95% interval ran from 0.00 to 3.30 points. The lexical variant rose from 16 to 21 candidates and matched the same 12 reference source/day positions. Those matches do not certify the event. The model removed one lexical candidate without costing a source/day match. [Paired comparisons](results/comparison.csv) · [Verified counts](results/summary.csv)

**Why the answers stayed flat.** Two of the four new source/day matches lacked a year. The other two failed identity and the requested role differed from occurrence. One added candidate described postponing a purchase. The postponement can happen even if the purchase never does. [Changed positions](results/changes.csv)

Neither split arm marked an accepted occurrence with an explicitly approximate date or nearby site on the mapped panel. The gain came from accepting an action without requiring its date link and changing the local wording checks. BEAM provides little direct evidence for the approximation rules in this run. [Field readings](results/positions.csv)

| Local duration scoring | Original | Corrected-v1 | Wrong per version | Withheld within grammar |
|---|---:|---:|---:|---:|
| Strict | 1/121 | 1/121 | 0 | 120 |
| Expanded | 2/150 | 2/150 | 0 | 148 |

Same two numeric answers under every policy. One falls outside the strict grammar. [Calendar results](results/calendar.csv) · [Paired outcomes](results/paired.csv). No official BEAM evaluation or paid inference.

## Fictional reports

Correct assignments at receipt → after later reference sightings. Each count covers 18 independent origins. Withheld includes ambiguous, conflicting and unknown results.

| Policy | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Previous checked | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |
| Previous fresh scope filter | 3 → 6 | 0 → 0 | 6 → 3 | 0 → 0 | 9 → 9 | 15 → 12 |
| Explicit sites only | 5 → 8 | 0 → 0 | 5 → 2 | 0 → 0 | 8 → 8 | 13 → 10 |
| Treat proximity as a point | 6 → 12 | 0 → 0 | 10 → 4 | 0 → 0 | 2 → 2 | 12 → 6 |
| Named site plus neighbors | 5 → 9 | 0 → 0 | 11 → 7 | 0 → 0 | 2 → 2 | 13 → 9 |
| Neighbors and wider approximate clocks | 5 → 9 | 0 → 0 | 11 → 7 | 0 → 0 | 2 → 2 | 13 → 9 |
| Any site for proximity | 5 → 8 | 0 → 0 | 11 → 8 | 0 → 0 | 2 → 2 | 13 → 10 |
| Wider ranges with supplemented fields | 6 → 10 | 0 → 0 | 10 → 6 | 0 → 0 | 2 → 2 | 12 → 8 |

The range policy recovered three final matches over the previous fresh filter. It trailed the checked control by five. The direct-report filter also excluded r14, a delayed firsthand report that the cached classifier marked as a relay. [Prior controls including supplementation](../temporal-qualifier-scope/results/dispatch.csv) · [New comparisons](results/routes-summary.csv) · [Case details](results/routes.csv)

## What happens when a reporter names a nearby landmark?

The [original key](../temporal-agreement/routes-key.csv) places every timed proximity report at the named landmark. Treating the landmark as exact looks good under that assumption. In a [separate exploratory test](stress.md), we moved the reported landmark one road away while holding the vehicle and route fixed.

| 16 location variants | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld | True vehicle excluded |
|---|---:|---:|---:|---:|---:|---:|---:|
| Point, receipt → final | 1 → 3 | 3 → 3 | 9 → 6 | 3 → 4 | 0 → 0 | 12 → 10 | 6 → 7 |
| Neighborhood, receipt → final | 1 → 4 | 0 → 0 | 15 → 12 | 0 → 0 | 0 → 0 | 15 → 12 | 0 → 0 |

For r01 with the reported landmark shifted to Junction, the point rule picked vehicle 2. The neighborhood kept vehicles 1 and 2, including the true vehicle 1. It withheld the assignment. The wider area includes the true landmark by construction. These 16 cases come from just six reports.

In three separate clock shifts, each tolerance gave two correct and one ambiguous at receipt, then three correct. Neither produced a wrong answer, conflict, unknown or candidate exclusion. [Stress results](results/stress-summary.csv) · [All variants](results/offsets.csv)

## Next experiment

Keep the candidate set and test what additional independent evidence resolves it. Start with a second partial plate or a second location observation. Include relays and corrections to check that repeating one report cannot masquerade as corroboration. Measure wrong assignments as well as the number resolved. Keep the previous checked policy as the control.
