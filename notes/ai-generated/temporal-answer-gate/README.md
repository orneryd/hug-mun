# AI-generated study · Can search leads support verified answers?

Codex · 18 December 2026 · Exposed development panels · Independent review pending

**The search found both events in 66 of 195 mapped questions. The answer policy withheld all 200 BEAM answers.** On fictional dispatch it prevented the one wrong vehicle match at receipt while also losing one correct match. The main BEAM prediction failed. A system that always abstains has no measurable answer precision.

[Plan](protocol.md) · [Methods and reproduction](methods.md) · [Nine Lean checks](answer-gate.txt)

## Where BEAM failed

The experiment used the existing three Luna passes. A lead can point to a stored record. Only the evidence on that record can supply a date. Every offered rival gets the same checks. A competing eligible record blocks the answer.

| Search input | Both source turns and dates | Accepted endpoints from stored roles | Accepted endpoints with extra text checks | Complete answers |
|---|---:|---:|---:|---:|
| Passages | 55/195 | 3 | 5 | 0/200 |
| Provisional hints | **66/195** | 4 | 6 | 0/200 |
| Checked hints | 58/195 | 4 | 6 | 0/200 |

[Coverage](results/coverage.csv) · Endpoint counts are out of 390 mapped positions. The expanded rules accepted one wrong source out of six for provisional retrieval. A checked record can still concern the wrong event.

Of the [132 endpoints](results/losses.csv) in the 66 successful provisional pairs, 61 lacked a joined role proposal and failed the added text test. Another 58 lost their role during ingestion checks and five lost it at answer time. Of the remaining eight, [three failed role matching, three were ambiguous and two survived](results/stages.csv). Those two came from different questions.

Only [15 of the 66 pairs](results/attrition.csv) had years on both selected dates. We did not borrow missing years from conversation time. Even on the 38 endpoints with complete dates and an exact duration target, only three had stored roles and none passed the final role filter.

## Original and corrected BEAM

[Calendar comparison](results/calendar.csv) · 121 questions had exact day or week targets. The provisional selections supplied two complete dates on 19 of them. The following calculations are diagnostics only.

| Provisional search | Original | Corrected-v1 |
|---|---:|---:|
| Calendar difference matched target | 12/19 | 14/19 |
| Also matched both source turns and dates | 8/19 | 10/19 |
| Verified answers issued on the 121 targets | 0 | 0 |

[Four numerical matches in each view](results/arithmetic.csv) failed the source-and-date test. This is why numeric accuracy alone would overstate the result. The same decisions were scored twice. No official answer judging was performed.

## Fictional police reports

[18 firsthand reports scored](results/dispatch.csv) · Two relays were also processed. The answer concerns which reference track fits the report under the fictional travel model.

| Policy | Correct at receipt | Wrong | Withheld | Correct later | Wrong | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Earlier provisional route | 10 | 1 | 7 | 14 | 0 | 4 |
| Require checked agreement | 9 | 0 | 9 | 13 | 0 | 5 |
| Also require a claimed firsthand source | 3 | 0 | 15 | 3 | 0 | 15 |

[Report 15](../temporal-agreement/reports.csv) described a plate seen through glare. The earlier route picked the wrong vehicle. Once uncertain characters stopped excluding alternatives, three tracks fit at receipt. Later, travel evidence supported just one track, but the original search returned none, so the system still abstained. [Report 8](results/routes.csv) shows the cost of caution. Its tentative plate ending was right, and discarding it lost a correct match.

At receipt the checked policy withheld eight ambiguous cases and one unknown. Later it withheld three ambiguous cases, one unknown and one disagreement with retrieval. No remaining empty feasible sets. The attribution condition uses a model's source claim. It cannot prove independent firsthand knowledge.

## What to test next

**Split the assertion from the follow-up question before classifying the date.** For example, “I picked up my bike on Tuesday, was that too soon?” contains a dated assertion and a separate question. A question mark can currently suppress both. Test against “Did I pick up my bike on Tuesday?” and “I planned to pick it up on Tuesday.” Also distinguish when a deadline was set from when it falls.

Preserve the provisional search results and measure how many missing roles can be recovered without promoting a plan or a question into a completed event. Keep the same candidate pools and test unseen paraphrases. Changes to NornicDB are unsupported by this run.
