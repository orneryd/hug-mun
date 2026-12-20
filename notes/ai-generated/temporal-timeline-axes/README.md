# AI-generated study · Can we put a draft back in order?

Codex · 20 December 2026 · Reused BEAM and fictional observations · Independent review pending

**Keep the original answer order.** Searching again found 47 more source groups. Qwen’s source choices made the ordering diagnostic worse. The bigger problem is getting the proposed events to match what the question asks for. No new full-suite grade. The [historical mean](../beam-m3/README.md) remains 62.43%.

## Why sorting alone falls short

For 200 ordering questions the saved Luna drafts contained 1,530 lines. The original judge paired only **224 of 1,536** expected events with a line. On 81 questions it paired none. No draft covered every expected event. We kept these pairings fixed so we could isolate how much line order mattered. BEAM can pair lines differently if we change their order and judge again.

| Ordering rule | Lines assigned a source | Mean normalized tau | Questions improved / worse vs draft |
| --- | ---: | ---: | ---: |
| Original draft | — | 23.52% | — |
| Strongest source, in conversation order | 1,518 | 23.23% | 27 / 33 |
| Earliest near match | 1,518 | 23.17% | 28 / 34 |
| Complete stated date | 50 | 23.50% | 0 / 2 |
| Example-free Qwen, in conversation order | 1,163 | 22.95% | 31 / 40 |
| Retry invalid questions one event at a time | 1,172 | 22.95% | 31 / 40 |
| Reference order for matched lines, extras last | — | 28.00% | 108 / 0 |

That last row uses the key after scoring. One draft or reference had duplicate items, so treat it as a diagnostic. Compared with the draft, Qwen lost 0.57 points (paired 95% interval −1.11 to −0.07). A source assignment indicates a candidate, with no independent guarantee of correctness.

**The judge disagreed with itself across two tasks.** Of 1,312 unpaired expected items, 530 received full credit and 77 partial credit when the evaluator read the whole response. Conversely 13 paired items got zero whole-answer credit. This exploratory comparison does not tell us which judgment was correct. A name or an action could be understandable across neighboring lines and ambiguous alone. Broadly related topics could also receive too much credit. The [paper, p. 6](https://arxiv.org/pdf/2510.27246v2#page=6) specifies equivalence and order for this ability. We kept that score intact.

[Per-question alignment](aligned.csv) · [Overlap](overlap.csv) · [Splits](ordering.csv) · [Paired changes](ordering-paired.csv) · [Assignments](evidence.csv)

## Did the second search work?

| Maximum reports | Search | Source groups / 2,745 | Complete / 200 | Supported items / 783 | Supported pairs in order / 2,976 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 192 | Previous | 1,358 | 57 | 280 | 385 |
| 192 | Draft terms | 1,358 | 57 | 300 | 447 |
| 192 | Terms and new reports | 1,405 | 57 | 305 | 465 |
| 384 | Previous | 1,882 | 88 | 255 | 307 |
| 384 | Draft terms | 1,883 | 89 | 285 | 388 |
| 384 | Terms and new reports | 1,891 | 88 | 283 | 380 |

The primary prediction of more complete sets at 192 failed. The expanded search improved group coverage on 41 questions and lost it on 16. Mean within-question gain was 1.46 points (95% interval +0.57 to +2.41). The last two columns are word and source checks on 108 questions with equal group and rubric lengths. For pairs the interval includes a loss. More reports share the same space and can leave less room for each quotation.

The blind router selected 234 questions. We made 215 local calls and left 19 single-line drafts unchanged. Of 20 invalid responses, six were ordering questions. [Isolated retries](retry-plan.md) added nine choices on ordering questions and changed no scores. Inputs stayed under 16,000 characters per pass. No new Luna answers or paid judgments. Both BEAM versions have identical ordering targets. The 150 numeric controls reused the [previous reader](../temporal-operation-router/numeric.csv). Its reserve route had 4 correct, 4 wrong and 142 withheld on original and 5 correct, 3 wrong and 142 withheld on corrected v1. The 2,000-question check covers retrieval across ten abilities.

[Coverage](summary.csv) · [Per-question results](questions.csv) · [Uncertainty](paired.csv) · [All abilities](citations.csv) · [Packet sizes](costs.csv)

## Which fictional witness should we ask first?

Ask **when report 20’s sighting happened**, then confirm report 5’s observation time. Among 180 compatible trips, the first two exact replies would reduce the worst case from 12 unresolved conclusions to **four**. Asking the first two varying fields alphabetically leaves eight. All branches reach zero with six exact confirmations. These replies are simulated. No new evidence was received.

Replaying the [visibility policy](../temporal-action-windows/stress-summary.csv) identified 11 of 18 vehicles at receipt and 15 at final review, with seven then three ambiguous, zero wrong and zero conflicts. At both stages, [observation times](clocks-audit.csv) gave 144 correct comparisons, zero wrong and nine open. Using receipt times for the sightings gave 110 right and 43 wrong. Four maneuvers were detected, zero false positives and 16 withheld including two relays. This fixture exercises the temporal rules separately. It has no Luna ordering drafts to re-sort.

[Reply scenarios](followups.csv) · [All branches](policy.csv) · [Protocol, code, evidence and proof limits](methods.md)

**Next test.** Compare each existing event line with a self-contained version that names the participant, action and object, backed by the exact source. Keep the same order. Independently check for omitted events, extra claims and changes in meaning before any new grade.
