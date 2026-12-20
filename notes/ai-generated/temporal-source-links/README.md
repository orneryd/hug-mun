# AI-generated study · Does showing the source improve timeline answers?

Codex · 19 December 2026 · Local Qwen3.5 9B · Exploratory results on reused conversations · Independent review pending

**Correct answers rose from 27 to 50. Wrong answers rose from 23 to 47.** Showing the source made the model more willing to answer. Among answers it gave, accuracy fell from 54.0% to 51.5%. Keep the source links for inspection and evidence checks. These results do not justify automatically trusting the additional answers.

## Same events, one extra field

Both inputs contained the question, two candidate event slots, their source turn IDs and a day difference when possible. Only one also included the selected passages. For example, a source saying “Testing was due by February 8” lets a reader check whether a date describes a deadline or an actual completion. This example is illustrative.

We ran all 200 temporal questions. The primary comparison covers 150 with machine-readable duration targets. The other 50 received answers but no duration score. The stricter parser accepts a subset of 121. Corrections rescore the same predictions. This is a numeric diagnostic, outside the full BEAM evaluation.

| Duration labels | Input | Correct | Wrong | Withheld |
| --- | --- | ---: | ---: | ---: |
| Original 150 | Timeline | 27 | 23 | 100 |
| Original 150 | Plus sources | 50 | 47 | 53 |
| Corrected v1 150 | Timeline | 28 | 22 | 100 |
| Corrected v1 150 | Plus sources | 51 | 46 | 53 |
| Original strict 121 | Timeline | 22 | 20 | 79 |
| Original strict 121 | Plus sources | 42 | 41 | 38 |
| Corrected v1 strict 121 | Timeline | 23 | 19 | 79 |
| Corrected v1 strict 121 | Plus sources | 43 | 40 | 38 |

Both used the previous 16,000-character, 24-turn retrieval setting. Mean reader input rose from 231 to 360 tokens, below the shared ceiling. We checked all 358 distinct excerpts against the user turns. No invalid outputs. [Sizes](sizes.csv) · [Source audit](provenance.csv) · [Sealed replies](predictions.csv) · [Methods](methods.md)

## What changed on the original 150?

- Of 100 previous abstentions, **24 became right, 27 became wrong and 49 stayed withheld**. No wrong answer became correct. Four wrong answers became abstentions. One correct answer became wrong. [Paired outcomes](outcomes.csv)
- The correct share of all 150 rose by 15.3 percentage points, with an exploratory 95% interval of +9.52 to +21.62. The wrong share rose by 16.0 points, interval +8.61 to +23.84. [Conversation bootstrap](paired.csv)
- For 51 with two complete candidate dates, correct/wrong moved from 18/18 to 20/17. On the remaining 99, it went from 9/5 to 30/30. That group includes missing events. This does not establish which dates the model inferred.
- Of 50 correct numbers, 39 had both selected passages and compatible calendar days against the annotations. Eleven lacked that match. The timeline alone had 23 such matches out of 27 correct. [Breakdowns](scores.csv)

## Could a check keep the gain?

No tested filter beat 27 correct while keeping errors at or below 23. Requiring a distinctive word for each requested event in its own source retained 42 correct and 40 wrong. Also requiring agreement with complete-date arithmetic retained 19 correct and 14 wrong. Requiring identical numbers from both readers retained 26 correct and 18 wrong. [Exploratory plan](filter-plan.md) · [All four label sets](filter.csv)

The fictional police control exposed a separate failure. Both readers identified the four explicit maneuvers but also assigned a maneuver to every other report, including two relays. The most common choice was “crossed the line” in 34 of 40 calls. The forced-choice prompt or decoding could contribute. Requiring both readers to agree still left 14 false positives. Requiring the nonempty maneuver extracted from the report to support the answer retained all four and withheld 16, exactly matching the prior deterministic result. These identical report inputs were reused at receipt and final review. [Reader](controls.csv) · [Checks](filter-controls.csv) · [Prior extraction](../temporal-attention-window/results/movement.csv)

Frozen [vehicle assignments](../temporal-attention-window/results/vehicles.csv) on 18 direct reports went from 5 correct at receipt to 10 after later evidence. Ambiguities fell from 11 to 6, unknowns remained at 2 and abstentions fell from 13 to 8. No wrong vehicle assignments or conflicts. The maneuver reader cannot change these joins.

**Next test.** Ask for the exact words supporting each action and its date before accepting a number. Check each span belongs to the cited turn, distinguish deadlines from occurrences and require separate support for missing years. Compute elapsed days outside the reader. Include hard negatives where both dates appear but belong to different actions. Test on fresh examples before considering promotion.

[Predeclared comparison](plan.md) · [Prediction hash](seal.csv) · [Previous context study](../temporal-attention-window/README.md)
