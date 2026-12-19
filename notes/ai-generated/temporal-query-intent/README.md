# AI-generated study · Which date did the question ask for?

Codex · 19 December 2026 · Exposed development sample · Independent review pending

**Two of the 13 blocked dates could be shown as plans. Zero became direct answers.** Neither date established attendance or completion. In this test “my meeting” can return “scheduled for that day, attendance unknown.” Asking “when did I attend?” still requires evidence that it happened.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [13 cases](results/recovery.csv) · [Exploratory follow-up](exploratory/recovery.csv)

## Were all 13 recoverable?

The [question review](review.csv) found one clear schedule request, five named events, two questions about actual starts, one about completion and four unclear requests. These are provisional Codex interpretations of 13 endpoints in ten questions. The earlier review established the role of the **source date**. It did not establish what the question wanted.

- The strict parser missed the one direct schedule request. The [follow-up](followup.md) recognized it, but three candidates passed. The question asked about a housewarming. Two other dinners also matched.
- Of the five named events, two yielded unique schedule leads. One lacked a usable request type. The other two each matched multiple mentions. Two potluck mentions shared a month and day. Two brunch mentions had different dates.
- All seven remaining dates stayed withheld. No plan became a reported occurrence or completion. That guarantee depends on the stored role being correct.

## Did it help overall?

Provisional retrieval found both referenced turns and compatible days on 66/195 mapped questions throughout. The counts below are **individual endpoints**, including qualified leads. Matching requires the referenced turn and a compatible calendar date. A missing year can still match.

| Request policy | Accepted | Matched | Wrong source | Exact intervals |
|---|---:|---:|---:|---:|
| [Previous agreement](../temporal-speech/results/coverage.csv) | 13 | 10 | 3 | 0 |
| [Strict](results/coverage.csv) | 8 | 6 | 2 | 0 |
| [Allow labeled plans](results/coverage.csv) | 11 | 9 | 2 | 0 |
| [Exploratory grammar with labeled plans](exploratory/coverage.csv) | 15 | 12 | 3 | 0 |

The first comparison failed. The [exploratory version](exploratory/changes.csv) added three matching planned dates across the wider sample and lost one matching occurrence. It kept three previous source errors, including an attendance match on the wrong report. It accepted both endpoints for one question, but a missing year blocked arithmetic. No exact interval was issued across 200 temporal questions on either rubric view, including 121 numeric day/week targets and 153 with broader wording. This is a component test. No official BEAM score was computed.

## Fictional reports

The [unchanged dispatch check](../temporal-speech/results/dispatch.csv) processed 20 reports with 18 independent origins. At receipt, eight matches were correct and ten withheld (nine ambiguous, one unknown). After later evidence, 13 were correct and five withheld (three ambiguous, one unknown, one mismatch). Neither stage issued a wrong match. Later candidate retrieval exposed one conflict. The [alternate sentence split](../temporal-speech/results/tail/dispatch.csv) gave nine correct at receipt, eight ambiguous and one unknown, then the same final counts. These reports exercise dispatch separately. They contain no comparable question-intent labels.

**Next test** · Compare distinctive activity words before grouping repeated accounts. Keep all source links. Ask whether two statements describe the same event before collapsing identical dates. Withhold conflicting dates unless a correction or separate event explains them. [Candidate diagnostics](exploratory/diagnostic.csv)
