# AI-generated study · Can independent event fields improve timeline answers?

Codex · 18 December 2026 · Exploratory on previously inspected BEAM data · Independent review pending

**The fields improved first-choice source selection by two questions. Answer credit fell by one point.** Keep the combined search baseline for answers. The new rules helped distinguish competing plans, but never linked both ends of a BEAM question well enough to calculate an interval directly.

We separated who acted, what they did, what they counted and how many, the deadline relationship and the precision of each date. Every arm had the same 16,000-character evidence ceiling. Luna answered and local Gemma assigned partial credit. These are mock scores for one ability.

| Measure | Combined search | With fields | With fields and clarification |
|---|---:|---:|---:|
| [Both cited groups visible](search.csv) | 172/195 | 172/195 | 172/195 |
| First proposed pair hits both groups in order | 57/195 | 59/195 | 59/195 |
| Any of first three pairs hits both | 75/195 | 75/195 | 75/195 |
| All parsed reference dates visible | 36/59 | 36/59 | 36/59 |
| [Original rubric points](reader.csv) | 130/200 | 129/200 | 129/200 |
| [Locally corrected rubric points](reader.csv) | 130.5/200 | 129.5/200 | 129.5/200 |

The first-choice change was +1.03 percentage points, with a paired 95% interval from 0 to +2.56. Both score changes were −0.50 points on a 100-point scale, with intervals from −1.25 to 0. The data allow a tie. The top three gained one question and lost one. The [usual panel](panel-comparison.csv) stayed at 13/22 and 13.5/22 because none of its inputs changed. Across [17 changed inputs](exposed.csv) the score went from 12 to 11 on both versions.

## What stopped it

- [Ingestion](inventory.csv) processed 163,559 user reports in 100 conversations. Among 727,199 assertion fragments the rules extracted 70,040 objects, 4,654 positive counts and 2,127 deadline relationships. These counts measure extractor output. Their accuracy is unknown.
- [Matching](selection.csv) produced 22 candidates for 17 questions. Each had only one end matched. Both first-choice gains still relied on a lexical match at the other end. **Zero questions qualified for exact day arithmetic.**
- [First failed check](attrition.csv) across 390 cited endpoints found 147 missing actors in the parsed question, 62 endpoints in unsplit questions and 52 missing question objects. Only 26 lacked a cited turn in the input. Twelve passed every check at a cited turn. The check order matters. A missing actor can reflect either omitted information or a parser miss.
- [Clarification controls](controls.csv) improved from [11 to 15 out of 15](../temporal-competing/README.md) on known examples. The one [BEAM clarification](example.csv) asked which of two plans with different quantities and deadlines was intended. All three responses scored zero. No follow-up answer was simulated.

## Two half-point losses

[Per-question results](temporal.csv) and inspection of the saved evidence and [original rubrics](../beam-full/methods.md) show that both readers declined a numeric answer in both cases. Gemma awarded partial credit only to the baseline. Wording and grading sensitivity could explain the difference.

- **500K-08-2** linked a study increase and a quiz improvement within a week. Both responses focused on missing calendar dates. A shared period could answer this question.
- **1M-34-1** paired a January 5 plan with a May 21 withdrawal. Both answers mentioned the dates. The reference expects 136 days. Assuming the same year, the difference is 136 days in a common year and 137 in a leap year. The quoted dates alone cannot select the year.

**Next test.** Parse milestones expressed without an actor, such as a deployment deadline. Keep all plausible actors until other evidence identifies one. Separately test shared periods and bounded answers when exact dates are unavailable. Score ambiguity and incorrect merges alongside answer credit.

[Protocol](protocol.md) · [Reader extension](extension.md) · [Methods, proof limits and replay](methods.md)
