# AI-generated study · How much of a timeline fits in 16,000 characters?

Codex · 19 December 2026 · Reused data · Independent review pending

**Short statements brought complete ordering source sets from 4 to 44 out of 200.** Saving dated statements first kept 43 sets and recovered 30 additional temporal pairs relative to compact selection. We raised the number of turns that could contribute evidence. These are source counts. The [full-suite answer scores](../beam-m3/README.md) are unchanged.

## What changed

Hug-Mun split 163,559 BEAM user messages into 895,248 source-linked statements. A temporary NornicDB graph for each conversation recorded the sequence of reports independently of dates inside them. After reading back the graph, we selected statements for 2,000 questions. Each retained its original turn and character range.

| Evidence presented | Complete ordering sets / 200 | Mean group coverage | Both source dates / 195 |
| --- | ---: | ---: | ---: |
| Original hybrid | 4 | 20.8% | 110 |
| Statements from the same 24 turns | 6 | 21.8% | 112 |
| Choose 24 by word overlap from a wider search | 3 | 19.9% | 108 |
| Whole user turns from wider search | 10 | 34.2% | 116 |
| Compact statements from wider search | 44 | 53.4% | 86 |
| Compact with original dates reserved | 43 | 53.2% | 116 |

The primary comparison gained 40 complete sets and lost none, paired 95% interval +13 to +27 percentage points. Keeping the same 24 turns gained only two. Wider search considered up to 192 turns, omitted assistant text and fit about 136 turns on average with dates protected. Every condition stayed under the same character ceiling.

Across all 1,444 questions with uniquely mapped user references, one statement from every cited turn survived on 790 with hybrid and 1,090 with dates protected. A sentence can come from the right passage and still miss the relevant detail.

## Where the timeline breaks

| Length | Complete sets with dates protected | Cited groups retained |
| --- | ---: | ---: |
| 100K | 33/40 | 216/227 |
| 500K | 8/70 | 328/675 |
| 1M | 1/70 | 544/1,503 |
| 10M | 1/20 | 54/340 |

Of 2,745 cited groups, **1,386 were outside the candidate pool**, 216 were lost packing the evidence, one failed to map and 1,142 survived. Only 57 questions had every required group available before packing. Conversation lengths differ in task mix and number of required groups.

For the 30,952 possible pairs of groups, the date-preserving reader exposed 5,067 in listed order, 96 reversed and 11 tied. All others lacked at least one side. On the 108 questions with equal numbers of rubric phrases and source groups, 357 of 783 groups had a shared content term in the retained evidence. Reading the entire selected turns could have supplied one for 440. Matching a word cannot verify an event.

[Results](summary.csv) · [Paired intervals](paired.csv) · [All abilities](suite.csv) · [Losses by split](loss-totals.csv) · [Methods and replay](methods.md)

## Did Qwen answer more questions correctly?

**No.** We tested the original and date-preserving evidence with the same example-free local reader. This uses the full hybrid snapshot and the new report graph. Earlier studies used different retrieval windows.

| Checked answers | Right | Wrong | Withheld |
| --- | ---: | ---: | ---: |
| Hybrid, original | 4 | 2 | 144 |
| Dates protected, original | 3 | 2 | 145 |
| Hybrid, corrected v1 | 5 | 1 | 144 |
| Dates protected, corrected v1 | 4 | 1 | 145 |

Both methods gave 2 right, 2 wrong and 117 withheld on the narrower 121 original labels and 3 right, 1 wrong and 117 withheld on corrected v1. The main comparison lost one correct answer with a paired 95% interval from −2.05 to 0 percentage points. No additional errors. The answer prediction failed.

Of the 195 mapped questions, compatible source and date pairs rose from 110 to 116. After ranking six options per endpoint both methods had 93 such pairs, trading five gains for five losses. Qwen selected 39 pairs against 35, gaining ten and losing six. Only four matched pairs passed the final checks, down from five. Numeric results use a different denominator.

**Failure case 500K-30-1.** The original selection gave five days. Both matching sources and dates survived the new shortlist. Qwen declined the first endpoint. The deterministic selector still chose both. This isolates the observed failure to selection, without identifying which wording or alternative caused it.

[Reader results](answer-scores.csv) · [Endpoint losses](answer-retrieval.csv) · [Per-question decisions](answer-decisions.csv) · [Intervals](answer-pairs.csv)

## Fictional reports

All 20 reports retained every visible statement at both cutoffs. The frozen reader and literal verifier recognized four of four maneuvers with zero false positives and 16 withheld, including two relays. The [vehicle resolver replay](vehicles.csv) put the correct vehicle in 16 of 18 direct candidate sets at both cutoffs. Unique correct assignments rose from five to ten. Ambiguities fell from eleven to six, unknowns stayed at two and abstentions fell from thirteen to eight. No wrong assignments or conflicts. These short reports did not stress the character limit.

## Next question

Can a search for each distinct action recover the missing groups in long histories? Keep the original high-confidence choices available. Check the extra statements for contradictions before presenting them to the reader. Measure whether the new evidence improves 500K through 10M and prevents the lost five-day answer without forcing a guess.
