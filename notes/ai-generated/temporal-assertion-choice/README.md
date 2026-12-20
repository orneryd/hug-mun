# AI-generated study · One assertion per event

Codex · 19 December 2026 · Local Qwen3.5 9B · Reused conversations · Independent review pending

**Six answers survived. Five matched original BEAM and all six matched corrected v1.** That is 4% coverage on the 150 numeric questions, with 144 withheld. The zero-error prediction failed on the original labels. Choosing the first ranked assertion gave as many correct answers but three more errors. The model also retrieved fewer complete pairs than the ranker. This is a local temporal study. The [full-suite result](../beam-m3/README.md) remains historical.

## What changed

Hug-Mun split each visible turn before reading questions. It retained source offsets, candidate calendar dates and uncertainty for each assertion. One example-free Qwen request chose a statement for each event independently. Code checked the two choices and followed calendar links from NornicDB. A deadline or a scheduled date can answer a question about that role. It cannot by itself establish completion.

| Approach | Original right / wrong / withheld | Corrected v1 right / wrong / withheld |
| --- | ---: | ---: |
| Previous word pointers with strict checks | 0 / 0 / 150 | 0 / 0 / 150 |
| Previous joint dates, calendar only | 20 / 31 / 99 | 21 / 30 / 99 |
| First ranked assertion, calendar only | 14 / 29 / 107 | 16 / 27 / 107 |
| Qwen selection, calendar only | 14 / 4 / 132 | 16 / 2 / 132 |
| First ranked assertion with checks | 5 / 4 / 141 | 6 / 3 / 141 |
| Qwen selection with checks | 5 / 1 / 144 | 6 / 0 / 144 |

On 10M-03-2 the graph returned 11 days between January 21 and February 1, 2025. The [pre-existing correction](../../../scripts/beam-full/temporal_overlay.py) accepts that number. [Earlier notes](../temporal-qualified/README.md) flag uncertainty about whether both events had started. Numeric agreement alone cannot settle that question. All six answers matched the mapped sources and compatible calendar days. On the narrower 121-label subset Qwen with checks gave 3 right, 1 wrong and 117 withheld on original, 4 right and 117 withheld on corrected.

The two checked selectors traded one right answer each. Qwen removed three errors, with an exploratory 95% paired interval from −4.58 to 0 percentage points for the change in error share. The [previous linked reader](../temporal-source-links/README.md) got 50 right and 47 wrong on original. The strict approach covers far fewer questions.

[Scores](scores.csv) · [Outcomes](outcomes.csv) · [Paired intervals](paired.csv) · [Decisions](decisions.csv)

## Where evidence disappears

The temporal subset has 200 questions. Five lack unambiguous mapped sources. The table counts whether a qualifying pair exists anywhere at each step. The first row checks source turns alone. Later rows require two different assertion spans with compatible calendar days and matching source turns. This proxy can match the wrong event in a cited turn.

| Stage | Questions out of 195 |
| --- | ---: |
| Both source turns visible | 176 |
| Both compatible date mentions in distinct assertions | 119 |
| Both remain in six candidates per event | 100 |
| One date per selected assertion possible | 83 |
| Both years explicit | 29 |
| Both pass time role and uncertainty checks | 9 |
| Qwen selected such a pair | 6 |

Of 195 mapped questions, 150 had both reference dates readable by the parser. Forty of the 176 with visible sources lacked a readable reference pair. These are measurement limitations. The count of 150 here is separate from the 150 numeric rubric targets.

Before the checks, Qwen matched 41 pairs against 55 for the deterministic selector and 60 for the prior joint method. It gained 15 pairs and lost 29 against the deterministic choice, paired 95% interval −13.33 to −0.52 points. Qwen abstained on 75 first events and 74 second events. The earlier pointer prompt had a pronounced second-event bias. Several inputs changed, so we cannot attribute that difference solely to removing the example.

Of 150 numeric questions, the first stopping reasons were 77 with an empty selection, 9 reusing one assertion, 15 with multiple dates, 31 missing a year, 7 uncertain and 5 with conflicting roles. Six passed. In the separate eligibility analysis, **none of the 54 pairs lost to missing years could get every missing year from another complete mention of the same month and day inside that question’s window**, even ignoring event identity.

[Source-only matches](source-hits.csv) · [Retrieval](retrieval.csv) · [Paired retrieval](retrieval-pairs.csv) · [Reference losses](loss.csv) · [Answer losses](reasons.csv)

## What if we keep undated statements?

A [follow-up](undated-plan.md) held the six choices per event fixed and varied which statements could compete. This measures the availability of evidence before Qwen. No extra model calls.

| Ranking | Both sources available | Both sources with matching days |
| --- | ---: | ---: |
| Dated statements only | 108 | 100 |
| All statements | 129 | 77 |
| Alternate the two lists | 133 | 94 |

Alternating gained 28 source pairs and lost three, but it also lost six compatible date pairs. The prediction that it would preserve all 100 failed. Ranking all statements first yielded four correct checked durations and no errors on either view. An undated statement can identify an action without telling us its date.

[Follow-up comparisons](undated.csv) · [Numeric results](undated-scores.csv)

## Fictional reports

The final maneuver check recognized all four direct observations, assigned no false maneuvers and withheld 16 of 20 at both cutoffs. This ties the deterministic extractor and recovers the prior miss on r10. Qwen also selected a statement about staying in a lane on r07. The literal check rejected it. Both relays were withheld. Only four positives were present.

The [vehicle resolver](../temporal-attention-window/results/vehicles.csv) is unchanged. Of 18 direct reports, correct assignments rose from 5 at receipt to 10 after later evidence. Ambiguities fell from 11 to 6, unknowns stayed at 2 and abstentions fell from 13 to 8. There were no conflicts or wrong assignments. This remains incomplete.

**Next test.** Keep a separate list of provisional event identities, including undated ones. Search for the date of each selected identity through its participant and action links. Keep the original list of date evidence intact. Check whether this recovers dated sources while rejecting a second similar event and a correction. Do not infer years from report timestamps.

[Report selections](reports.csv) · [Controls](controls.csv) · [Methods, code, proofs and replay](methods.md)
