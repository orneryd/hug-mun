# AI-generated study · Should we retrieve the beginning of a discussion?

Codex · 20 December 2026 · Reused development data · Independent review pending

**Keep ordinary ranking for the next control.** Starting from discussion openings found more words from expected events. Qwen recovered fewer events in its answers. The 12-question comparison is too small to establish either approach as better.

## What reached the answer?

Both searches kept the same first page and allowed 32,000 evidence characters total. Qwen saw the original excerpts in report order and answered once, without examples. Local Gemma judged event pairs. The ordering rubrics are identical in original and corrected BEAM.

| Approach on the same 12 questions | Mean event recall | Mean normalized ordering |
| --- | ---: | ---: |
| Earlier Luna draft and linked Qwen answer | 39.46% | 40.26% |
| Two pages by rank, Qwen alone | **42.60%** | **44.20%** |
| Visit discussion openings on page two | 35.61% | 39.20% |

Only the last two rows isolate the routing policy. The first changes the model sequence and how much evidence Qwen sees. Openings won on recall twice, tied six times and lost four times. The change was −6.99 percentage points (paired 95% interval −18.07 to +3.13). Ordering changed by −5.00 points (−14.28 to +2.71). [Question scores](grades.csv) · [Paired estimates](reader-deltas.csv) · [Earlier comparison](earlier.csv)

**A failure worth testing.** One question asked about using music in university activities. With ranked reports the judge matched five of seven events. With discussion openings Qwen listed steps toward getting an instrument and matched none. Both had the same first-page wording hits for six of seven targets. Omitting this one question after seeing the results would shrink the recall difference to about one point. We kept it.

Across 96 expected events, the judge matched 40 with rank and 34 with openings. Openings gained ten and lost sixteen. All sixteen losses had the same wording status under both methods. Ten had hits in both, including seven on the shared first page. Six had none in either. Wording alone cannot tell us whether the reader ignored a relevant passage, the passage lacked context or the judge missed a valid answer. [Event trace](matched.csv) · [First-page flags](events.csv)

## What reached the reader?

The [previous audit](../temporal-single-event/README.md) found 838 events missing from the draft alignment whose wording was outside the selected reports. The two counts below ask different questions. Strict assignment uses a citation group at most once. The 838-item diagnostic checks each target independently.

| Search | Strict wording matches / 1,536 | Earlier omissions with wording / 838 |
| --- | ---: | ---: |
| Shared first page, 16,000 characters | 499 | 248 |
| Revisit the ranked reports | 694 | 384 |
| Visit discussion openings first | **712** | **410** |
| Continue to new reports | 687 | 409 |
| Other reports in the same discussions | 682 | 401 |
| Mix earlier and new reports | 695 | 391 |

On 200 ordering questions, openings increased mean strict coverage by 1.00 point (−0.27 to +2.23, 37 wins, 142 ties, 21 losses). The unrelated two-word control counted 59 matches by rank and 56 by openings. Among the 838, openings gained 43 and lost 17 against rank. For the 53 of those omissions in the reader trial, wording matches rose from 25 to 26 and answer matches fell from 18 to 17. [Counts](order-total.csv) · [Paired changes](changes.csv) · [Transitions by length](transitions.csv)

Across all 2,000 questions in each version, 1,444 supported the citation check. The number with every cited report visible rose from 1,168 to 1,170, while those with at least one complete assertion in every cited report fell from 1,166 to 1,157. Three duration rubric edits did not change these totals. No new full-suite answer grade. The [62.43% mean](../beam-m3/README.md) is historical. [Both versions](suite.csv)

Exploratory wider search gained 93 of the 838 and lost 94 relative to openings. Counting entire reports without a length cap yielded 928 strict matches for continuation versus 798 for openings. With the same pool of up to 384 candidates, alternating ranks across the two pages improved on a contiguous split, 681 versus 634 (+3.97 points, +2.58 to +5.39). Neither beat 712. [Wider search](extra/transitions.csv) · [Uncapped](extra/ceilings.csv) · [Repacking](packing/changes.csv)

## Fictional reports

Each cell counts correct / wrong / withheld links among 18 firsthand targets. At receipt only 15 had a possible counterpart. All 18 did after later reports. The graph check requires agreement across every feasible trip.

| Witness selection | At receipt | Final |
| --- | ---: | ---: |
| Word search then Qwen | 5 / 5 / 8 | 10 / 5 / 3 |
| Graph candidates first, then Qwen | 6 / 6 / 6 | 14 / 2 / 2 |
| Word search, Qwen and graph check | 4 / 0 / 14 | 9 / 0 / 9 |
| Graph first, Qwen and graph check | 5 / 0 / 13 | 14 / 0 / 4 |
| Same with complete witness reports | 4 / 0 / 14 | 12 / 0 / 6 |
| Graph agreement alone | **10 / 0 / 8** | **15 / 0 / 3** |

Restoring full reports recovered r05 but lost r01, r08 and r15. Reserving one menu position for an otherwise missing supported witness and checking all three reached the graph-only result. Both packing layouts fit the complete reports, so they reused the full-report selections. [Short statements](police/reports.csv) · [Complete reports](context/reports.csv) · [Reserved position](extra/reports.csv) · [Packing](packing/reports.csv)

Vehicle ambiguity fell from seven to three with no conflicts. Among 180 final feasible histories, each of r06, r19 and r20 has a pair agreeing on all other witnesses and the observation minute but assigning a different vehicle. A ranker can guess. Under these assumptions it cannot guarantee a unique identity. [Counterexamples](extra/cases.csv)

## Next test

Keep the same evidence and have the reader identify the requested activity separately from its broader topic before selecting events. Compare against ordinary rank on unchanged packets. Count both newly matched and lost events, including cases with relevant vocabulary but the wrong activity. In the fictional case, keep ambiguous candidates visible and measure what extra observation would distinguish them.

[Methods, code and verification](methods.md)
