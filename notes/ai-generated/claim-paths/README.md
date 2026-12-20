# Which report links should survive retrieval?

AI-generated study · Codex · 20 December 2026 · Reused development set · Independent review pending

**Keep the ordinary search results available.** Using the question before trimming the graph recovered some missing pairs. The best guided run found both required sources on 63 of 180 updates. Ordinary retrieval found 64. The starting hybrid list already found 65. None of these runs improved full-budget source coverage.

[Methods and replay](methods.md) · [Paired comparisons](paired.csv) · [Where the earlier pairs went](funnel.csv) · [Controlled errors](controls.csv)

## Where the missing links went

In the [previous study](../find-prior/README.md), 53 questions had both reports available but no link between them. In the [post-score audit](missing.csv), 52 of those 53 had at least one pair of clauses that passed the new checks. One lacked a shared nominal anchor. Of the other 52, the primary graph kept 10 and discarded 42 at the link limit.

| Link selection | Linked out of 53 | Reached top two out of 53 | Top two across 180 | Paired control across 180 |
|---|---:|---:|---:|---:|
| [Score all reports together](primary/summary.csv) | 10 | 3 | 43 | 48 |
| [Use question after trimming](focused/summary.csv) | 9 | 3 | 43 | 50 |
| [Protect each report’s best link](reserved/summary.csv) | 7 | 3 | 59 | 60 |
| [Use question before trimming](early/summary.csv) | 23 | 10 | 59 | 58 |
| [Use both endpoints’ retrieval ranks early](rrf/summary.csv) | 25 | 11 | 63 | 64 |

The paired control omits the clause eligibility and bonus. All arms used NornicDB guided retrieval and projected claim-to-claim links. No attention reranker ran. A hit needs at least one earlier and one updated source in the first two results, in either order.

The first method gained 8 pairs and lost 24 relative to the earlier guided run. Moving the same question score ahead of trimming improved 43 to 59. The final variant gained 12 and lost 8 versus the earlier 59. The difference of +2.22 percentage points has a descriptive 95% interval from −2.72 to +7.22. Compared with ordinary search, it gained just one and lost two. These follow-ups reused the questions that suggested the changes.

**The structured rules still leave several possible links competing for a place.** The final graph contained a cited pair for 106 questions, yet only 63 reached the first two positions. An uncited pair may still be valid. These counts do not establish factual accuracy.

## Full-budget check

All five variants ran on all 2,000 questions, with the original and corrected rubrics scored separately. Complete user-citation coverage remained **1,209/1,444 overall** and **175/189 for knowledge updates** under the same 32,000-character ceiling. Remaining questions lacked suitable user-only citation sets. None of the five structured joint-scoring variants changed the measured target-word counts. Source presence alone does not show that a model could answer. No answers were generated or officially judged.

The primary, protected and final structured searches returned a path on 2,000/2,000 questions. The late four-link method fell back to ordinary retrieval 6 times. Early question scoring did so once. Across the three guided calls per question and five variants, 29,978 leading pairs passed the stored edge-link check. [Per-question paths](rrf/paths.csv) and other variant directories include all attempts.

## Why names and dates still matter

On [20 synthetic contrasts](../temporal-role-match/contrasts.csv), using the guided top pair as a forced decision picked 2 correct and 18 wrong, including seven cases requiring abstention. Requiring [a unique role match](control-scores.csv) selected 8 correctly, selected none incorrectly and withheld 12. Five withheld cases had a valid answer.

- Bypassing the initial term filter on the two alternatives recovered one additional valid answer. “I fixed my bike” and “I repaired my bicycle” can describe the same action without sharing an informative surface term.
- With the original name June, the parser found 9 of 13 valid matches. [Changing that synthetic name](name-scores.csv) to Elena or James recovered 13 of 13 with seven correct holds each. This is a sensitivity check on reused examples.
- In [12 separate sentences](calendar-check.csv), the parser tagged every June as a date. Trying alternate names as a search hint rescued four of five person readings but treated “June ends on a Tuesday” as a person. Both ambiguous “by June” examples stayed unresolved. Keep alternate readings provisional.

## Fictional vehicle reports

[Vehicle decisions](vehicles.csv) stayed at **11/18 correct on receipt** and **15/18 at the final cutoff**. Wrong assignments and inconsistent histories stayed at zero. Seven decisions were withheld initially and three remained ambiguous. Budgets and original reports were unchanged.

All five free-text graphs missed the four earlier-report and contributor pairs. The travel solver’s own links retrieved 4/4. The four share a single later report. The solver had already worked out which choices disappeared when that report arrived. This shows the value of retaining an explanation for a deduction, without establishing that words alone can discover it.

## Next test

For the 43 questions where the final graph contained a valid pair but chose another, examine which statement in each report supports the requested change. Compare ranking the two supporting statements with ranking their entire reports. Preserve the ordinary search and measure both recovered and displaced pairs. Keep corrections subject to the [existing admission checks](../find-prior/README.md).
