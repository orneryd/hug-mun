# AI-generated study · Does attaching dates to milestones improve answers?

Codex · 18 December 2026 · Exploratory · Independent review pending

**No gain on this panel.** Milestone hints changed 14 of 22 evidence packets. Twenty-one scores tied and one lost half a point against a questionable reference. No real report matched the narrow exact-offset rule, so this experiment cannot estimate the benefit of showing inferred dates.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Paired results](comparisons.csv) · [Scores](grades.csv)

| Ingestion | Original points / 22 | Corrected v1 points / 22 |
|---|---:|---:|
| Deterministic control | 12.5 | 12.5 |
| Deterministic with milestone links | 12 | 12 |
| [Earlier Qwen 35B assistance](../temporal-ingest-luna/README.md) | 11.5 | 12 |
| [Earlier Luna assistance](../temporal-ingest-luna/README.md) | 11.5 | 12 |

These are local Gemma mock grades on Qwen 35B answers. The paired difference on both versions was −2.27 percentage points, descriptive 95% interval −6.82 to 0. The 11 conversations were selected and previously examined. No winner or official BEAM score follows. Of 36 unique reader requests, 14 were fresh. Of 38 distinct grading requests, 13 were fresh. The original 22 controls matched the earlier records. No paid requests.

## What reached the reader

- [Ingestion](bindings.csv) proposed 3,017 links among 4,266 dated turns. The Lean gate accepted 2,799 tentative attachments, comprising 2,225 point labels, 476 deadlines and 98 reference days. It rejected 218 proposals. No independent semantic accuracy estimate.
- [Exposure](exposure.csv) changed 139 of 200 packets and the turn set in eight. There were 787 visible literal-date hints, one unknown successor start and no exact inferred dates. Counts include repeat appearances. On the 22-question panel there were 84 literal hints and two changed turn sets.
- [Coverage](coverage.csv) was identical question by question at 169/195 complete source groups and 36/59 with all parsed dates visible. Both arms stayed within 16,000 characters. The same saved NornicDB retrieval decisions fed each arm.

## The meeting case

BEAM 100K conversation 2, temporal question 2, source IDs 0 and 50. The deadline applies to MVP completion. Two weeks are reserved for later work. The new packet explicitly marked the testing start unknown. The reader still treated the deadline as the end of testing and subtracted two weeks. Both answers gave seven days and received zero.

The [separate calculation](conditional.csv) uses March 15 as the meeting day. If completion is on April 5 and testing starts immediately, elapsed time is 21 days. A one-day delay gives 22 with the same testing duration. Neither assumption is verified. The [diagnostic](diagnostic-plan.md) is manually anchored and receives no benchmark credit.

## The only score change

BEAM 500K conversation 4, temporal question 2, source IDs 102 and 212. The first report describes work already started without a start date. The second gives February 25, 2024 for beta release. The turn set was identical. Both answers acknowledged the missing date, then used other milestones as proxies. Gemma gave the control 0.5 and the new answer 0. Neither establishes an actual start.

The [original reference](../beam-full/methods.md) assumes early November 2023 and asks for about 135 days. The [calendar check](reference-check.csv) gives at most 116 elapsed days from any November date. A 135-day interval implies October 13. This is an internal inconsistency, not evidence for October 13 as the actual start. Flag for independent review as underdetermined. Both label sets and all grades remain intact.

## Next experiment

Before the reader answers, require two supported endpoints for an unconditional duration. Otherwise return the missing endpoint and a separately labelled conditional calculation when assumptions are available. Test on independently labelled examples of exact, bounded and underdetermined intervals. Track unsupported exact answers alongside coverage so abstaining on everything cannot look successful.
