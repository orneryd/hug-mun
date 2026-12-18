# AI-generated study · Can one message supply two events?

Codex · 18 December 2026 · Exploratory · Independent review pending

**Yes, in two of the 19 cases that required it. Overall ordered citation matches fell from 38 to 32 out of 195.** The strongest lead came from a separate test that kept question-like material searchable. It has no new answer grades.

[Protocol](protocol.md) · [Methods and proof limits](methods.md) · [Ordered matches](matches.csv) · [Paired comparisons](paired.csv)

## Selecting both events

| Method | Pairs attempted | Ordered matches | Precision |
|---|---:|---:|---:|
| Earlier independent Qwen fallback | 110 | 38 | 34.5% |
| Earlier first lexical choice | 148 | 45 | 30.4% |
| New separate first choices | 140 | 32 | 22.9% |
| Joint, different turns only | 151 | 30 | 19.9% |
| Joint, allow one turn | 151 | 32 | 21.2% |
| Joint, Qwen on unresolved pairs | 150 | 32 | 21.3% |

The prediction failed on both count and precision. The assisted arm gained 19 and lost 25 versus earlier fallback. Its ordered match rate changed by −3.08 percentage points (95% conversation bootstrap interval −9.79 to +3.63). Qwen gained two matches and lost two versus deterministic joint ranking. At 150 attempts each, both joint variants matched 32. Only 41 of 195 had an ordered match in the three proposed pairs. Better selection among these choices has limited room to help.

Two same-message matches survived inspection. In 100K-15-1 a purchase and a reorder had month and day but no stated year in those spans. In 500K-21-1 a reader started a book on a stated date and had finished a chapter **by** a later date. That upper bound does not establish the exact finish date.

Both joint methods calculated three [elapsed intervals](decisions.csv). The 14, 11 and 13 days for 10M-01-1, 10M-03-2 and 500K-31-1 respectively matched the original reference answers and cited turn order. Only the latter two had full dates in both reference time points. All three came from different-turn reports. They also worked with independent choices on the new index. The previous primary run calculated none. Three answers cannot establish reliability.

## Answer quality

| [Local Gemma credit](grades.csv), 22 questions | Original | Corrected v1 |
|---|---:|---:|
| Earlier epoch | 12.5 | 13 |
| Earlier guarded quantity hints | 11.5 | 12 |
| Previous independent fallback | 10.5 | 12 |
| Joint | 10.5 | 11.5 |
| Joint with Qwen on unresolved pairs | 10.5 | 11.5 |

Each joint variant changed 17 of 22 evidence packets. Only 19 distinct new Qwen reader requests and 20 fresh Gemma judgments were needed. Turn coverage remained 169/195 and date coverage 36/59. The corrected change was −2.27 percentage points, with a [paired 95% interval](comparisons.csv) from −6.82 to 0. These are exploratory local grades, outside official scoring.

The only lost half point was 100K-01-1. Both suggested milestones were in turn 3. The reader identified January 15 and March 15, 2024, then treated each month as four weeks. The interval is 60 days, or eight weeks and four days. The strict date gate supplied no calculation for these ranges. The original reference says four weeks, yet the mock judge credited the eight-week answer. This illustrates why we need to check arithmetic independently of the judge. [Existing correction](../temporal-coverage/README.md) · [Run hashes](hashes.csv)

## Why did selection regress?

| [Exploratory retrieval only](diagnostic.csv) | Ordered matches / 195 |
|---|---:|
| Strict sentences | 32 |
| Strict split pieces | 32 |
| Retain uncertain language | 39 |
| Retain question-like material | 48 |
| Retain both, whole sentences | 56 |
| Retain both, split pieces | 58 |

Keeping both gained 33 matches and lost seven relative to strict splitting. Using unfiltered sentences only when the strict selector had no pair yielded just 34. Filtering early often left a plausible wrong pair. Citations measure the report, so 58 does not mean 58 verified answers.

**Next test.** Let all evidence compete for retrieval. Store assertion status separately. Require the relevant part of the report to support an event before accepting its date. Test whether the 26 additional net matches turn into correct intervals at the same budget.
