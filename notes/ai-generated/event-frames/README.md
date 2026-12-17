# AI-generated study · Does classifying events help retrieval?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Broader links found more reports. The classifier still confused requests and goals with things that happened.** Keep links available for search. Do not let them update trusted state.

[Protocol](protocol.md) · [Methods](methods.md) · [Lean rules](../../../evidence/identity/Frames.lean) · [13 theorem checks](axioms.txt) · [Source inspection](review.csv)

## Reading the results

Across [100 BEAM conversations](stores.csv), the classifier admitted 187,287 action mentions and 2,359 measurements from 806,668 spans. Each new link joins two reports in the same conversation. The event rule matches a participant and role plus the event family, or a property and unit. The looser rule matches the participant alone.

| Evidence measure | Previous split graph | Add event links | Add participant links |
|---|---:|---:|---:|
| [Primary ordering groups](summary.json) out of 2,311 | 844 | 847 | 854 |
| [All eligible ordering groups](coverage.csv) out of 2,590 | 909 | 913 | 921 |
| Update questions with required numbers out of 164 | 143 | 143 | 143 |
| [Missed groups potentially reachable](opportunity.csv) out of 1,681 | [1](../provisional/opportunity.csv) | 50 | 126 |

The primary event gain was 0.13 percentage points with a 95% paired interval of 0 to 0.29. The exploratory participant gain was 0.43 points with an interval of 0.17 to 0.75. No group was lost in either comparison. The reach row counts possible links under each grouping separately. Only 711 missing groups contained any report with an admitted mention. Reaching the report can still retrieve the wrong sentence.

## Did the answers improve?

[Qwen 35B with Gemma grading](mock.json) rose from **12.5 to 14 points out of 32**. Ordering went from 2 to 3 out of 16. Updates went from 10.5 to 11 out of 16. Three half-point gains, 29 ties, no losses. Nine full-credit answers in each arm. The paired change was +4.69 percentage points with a descriptive 95% interval of +1.56 to +7.81. Only eight previously studied conversations were sampled. This local mock is not an official score.

[21 prompts changed](mock.csv). Under actual reader budgets, [every pair had the same cited hit count and numeric visibility](reader-coverage.csv). On the module-coverage question, both answers highlighted the broader 85% figure even though the requested number was 78%. Adding code fragments moved the grade from zero to half. The trial does not establish better reasoning. The [earlier hybrid](../ledger-chain/README.md) still scored higher at 15.5/32.

## What Lean caught and what it missed

The [24 synthetic examples](controls.csv) went through the actual parser. All 12 intended positives grouped as expected. Ten of 12 intended abstentions were held. Two false positives passed.

- A target of 90% coverage looked like an achieved measurement.
- A command to repair a bike got the same key as an actual repair.

Lean checked that the classifier rejects inputs labeled as questions, negatives or plans, and that a measurement requires distinct source spans and a single recognized quantity. In both failures the parser supplied a report label. The proof does not establish that the label is true.

The [predefined AI inspection](review-plan.md) found 6 plausible connections, 9 mismatches and 9 unclear pairs among 24 sampled additions. Among 12 sampled measurements, 7 had a mismatched subject or property, 4 were unclear and 1 lost an upper bound. These small samples need independent review.

**Next test.** Separate requests, goals, examples and code from reported events before assigning a participant. Preserve comparisons such as “under 10 ms” and require evidence connecting a measurement to its subject. Compare the new labels on unseen examples before using them for state changes.
