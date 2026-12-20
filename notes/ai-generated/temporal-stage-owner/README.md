# AI-generated results · Whose event happened?

Codex · 19 December 2026 · Exposed BEAM temporal questions and synthetic cases · Independent review pending

**Adding an owner prevented one wrong-bike answer in ten scripted histories. It recovered no BEAM dates.** In the real benchmark panel, only 12 of 400 endpoints had a possessive anchor on the question and at least one candidate. None had a competing known owner. The test had little opportunity to distinguish people this way.

[Plan](protocol.md) · [Methods and papers](methods.md) · [Frozen decisions](results/frozen.csv) · [Lean checks](stage-owner.txt)

## The bike example

Mara says she booked her bike for March 8. Jo says her bike was repaired on March 7. When was Mara’s bike repaired?

| Evidence supplied | Expected response |
| --- | --- |
| Mara and Jo have separate bikes | Unknown |
| An explicit record links both speakers to the same bike | March 7 |
| They actually share one, but the link is missing | March 7 in the hidden key. Withhold or ask whose bike it was. |

In the first and last histories the inputs are identical. Picking a day is wrong in one world. Withholding loses a point in the other. The [eighth theorem](../../../evidence/identity/StageOwner.lean) formalizes this limit for any deterministic function given the same inputs. It cannot establish which real reports describe the same bike.

[Ten histories](results/bikes.csv) had six answerable dates and four requiring abstention. Each ran twice, with “my bike” and with explicit names. Both wordings gave identical results. Counts below are per wording.

| Rule | Right dates | Wrong dates | Correct abstentions | Missed dates |
| --- | ---: | ---: | ---: | ---: |
| Require one mention | 0 | 0 | 4 | 6 |
| Require one directly supported repair | 5 | 1 | 3 | 1 |
| Also check the owner | 5 | 0 | 4 | 1 |
| Also block unresolved mentions | 4 | 0 | 4 | 2 |

[Before answering](results/bike-scores.csv), owner grouping eliminated all three erroneous pairings of different bikes but split one of 12 same-bike pairs. The extra caution also withheld a confirmed repair when a second one was merely possible. These results depend on supplied speaker labels, a tiny grammar and explicit links. They do not establish that a model can infer ownership from conversation.

## BEAM

The [four policies](results/summary.csv) returned the same nine verified source and date matches out of 390 mapped endpoints. No verified dates missed. Two of 195 mapped questions had both dates verified. No new decisions passed among the [17 ambiguous endpoints](results/availability.csv). All [paired changes](results/paired.csv) and their interval bounds were zero on this sample.

The [original and corrected-v1 checks](results/calendar.csv) each returned two correct durations out of 150 locally parseable questions and withheld 148. The stricter grammar scored one correct out of 121 and excluded the other returned answer. Neither grammar scored a wrong duration. This was a 200-question replay at the previous context budget. The full suite and official judge were not run.

### Why the extra leads failed

The less restrictive policies proposed [three alternative mentions](results/alternatives.csv). All three missed the annotated source and day. They were never allowed to replace the frozen choices. The cautious policy proposed none.

An exploratory [comparison of the three](results/leads-audit.csv) found that each matched only on topic beyond its normalized action. In 1M-29-1 the question asks when someone joined a league. The other passage describes a different person attending a match. The [existing action map](https://github.com/orneryd/hug-mun/blob/3c48f01bf70b13d79c255c7b74bf454f90056a15/scripts/ledger-first/stage_rules.py#L25-L27) converts joining and attending to one action. The two other cases matched scheduling language across different appointments.

Among 180 mapped endpoints where [identity failed first](../temporal-origin-intersection/results/reasons.csv), 72 selected mentions already matched the annotated source and day. The [exploratory breakdown](results/identity-audit.csv) found 41 of these lacked an action on one or both sides, 30 had different normalized actions and one lacked a shared identifying detail. Matching a source and calendar day does not prove the event or mean that relaxing the action check would recover those dates.

## Fictional sightings

[All 20 reports](../temporal-agreement/reports.csv) were replayed. The [score](results/reports.csv) counts 18 observations, excluding two relays.

| Rule | Correct at receipt → final | Ambiguous | Unknown | Withheld |
| --- | ---: | ---: | ---: | ---: |
| Allow independent reports | 5 → 10 | 11 → 6 | 2 → 2 | 13 → 8 |
| Require the same reporter | 5 → 9 | 11 → 7 | 2 → 2 | 13 → 9 |

Both had zero incorrect assignments and zero conflicts. Report r05 narrowed r01 from two vehicles to one at the final cutoff. The negative control disabled that independent evidence. The reporter and the object being described need separate identifiers.

## Next experiment

Keep broad action families for finding candidates. Preserve the original verb, participant role, object and event stage on every assertion and question. Compare the current single action with separate fields for the activity and what someone did in relation to it. Include joining versus attending, booking versus visiting and a second appointment of the same type. Test both lost matches and false substitutions. Keep the 72 reviewed cases diagnostic and add unseen contrasts before making a general claim.
