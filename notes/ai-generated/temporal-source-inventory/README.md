# AI-generated study · Did the answer miss the event?

Codex · 20 December 2026 · Reused development data · Independent review pending

**Use draft words to search whole messages, then choose assertions.** This exploratory variant provided strict source matches for 582 of 1,536 expected events, up from 557. Searching by the single strongest assertion yielded 567. No reader has answered with those two new variants yet. This is a source audit plus a small local reader comparison. The [full-suite mean](../beam-m3/README.md) remains 62.43%.

## Where did the 915 events go?

The [previous audit](../temporal-layout-reader/README.md) could not pair 915 of 1,536 expected events with a draft line. We asked a separate Qwen reader to check each event against the entire saved Luna response. The model saw no earlier decisions. It could accept more than one reference for the same line.

| Qwen reading | Earlier unpaired | Earlier paired | Different conversation |
| --- | ---: | ---: | ---: |
| One line suffices | 112 | 341 | 7 |
| Several lines together suffice | 17 | 46 | 3 |
| Incomplete or contradictory | 201 | 148 | 21 |
| Absent | 585 | 86 | 169 |
| Total | 915 | 621 | 200 |

Qwen judged 14.10% of previously unmatched items supported versus 5.00% of controls. The difference was 9.10 percentage points (95% interval +4.74 to +13.32). It also rejected 234 earlier matches as incomplete or absent. This disagreement does not justify raising the score. A blinded Codex reading of 24 cases agreed with Qwen on 14 four-way labels and 22 binary full-support decisions. Neither reader found a positive among the nine unpaired items in that small check. The 129 potential recoveries still need independent review. [Counts](labels.csv) · [Interval](audit-delta.csv) · [Review](agreement.csv)

Of the 585 judged absent, 263 lacked comparable event and source-group counts, and 66 lacked enough overlapping words in a cited user assertion. That leaves 256 where the full graph had a strict word match. The previous layout alone showed 24, the new chain alone showed 26, both showed 31, and **neither showed 175**. This is a comparison of two later layouts against earlier answers. It does not show which sources the original answerer saw. [Where items were found](gap.csv) · [Index assumptions](methods.md)

## Can we build the inventory before answering?

We rebuilt all 100 conversations in isolated NornicDB graphs. Original and corrected BEAM have the same 2,000 questions. We measured both versions and their aggregate evidence diagnostics agreed. Each pass has a 16,000-character evidence allowance. The new question-first layouts use one pass. Draft layouts also draw on a prior first pass. No reference terms enter retrieval.

| Selection rule | Complete citations / 1,444 | Strict / 1,536 | Two words / 1,536 | Unrelated / 1,536 |
| --- | ---: | ---: | ---: | ---: |
| Previous draft layout | 1,141 | 557 | 651 | 30 |
| Same messages, choose statements with the question | 1,141 | 511 | 599 | 37 |
| New hybrid search | 1,144 | 506 | 589 | 37 |
| Also boost similar neighboring messages | 1,168 | 499 | 578 | 36 |
| Also add common topic terms | 1,168 | 475 | 559 | 37 |
| Chain messages, use draft terms inside them | 1,168 | 541 | 630 | 32 |
| Let extra statements compete on previous messages | 1,141 | 553 | 634 | 27 |
| Let extra statements compete on chain messages with draft | 1,168 | 533 | 619 | 29 |
| Add draft words to message search and statement selection | 1,166 | 582 | 673 | 31 |
| Rank by the strongest assertion with those words | 1,161 | 567 | 662 | 32 |

Complete citations require at least one excerpt at every cited user message for questions with usable links. Strict matches require a cited source group, two shared terms and at least half the filtered reference vocabulary. A match can still describe the wrong event. The 200 ordering questions contribute 1,536 expected events. [Ordering totals](order-total.csv) · [All ten abilities](suite.csv)

The primary chain comparison lost 3.35 percentage points in average strict support per question (95% interval −5.71 to −1.00). Adding neighbors alone to the new hybrid rank changed it by −0.13 points (−1.01 to +0.75). Restoring draft terms inside the chain messages gained 2.65 points (+0.71 to +4.57). These are [paired estimates](changes.csv). The latter comparison was exploratory.

If we could show every statement from those same messages, strict support would reach 753 for the original set and 747 for the chain. This [uncapped diagnostic](ceilings.csv) suggests that selecting evidence within messages is still costly. Allowing extra statements to compete raised average retained reference words from 73.54% to 78.58% on the original set. On 856 questions with a matched control the gap over unrelated terms narrowed from 11.98 to 8.49 points. More words alone do not establish better answers.

## What would have helped the 175?

[Expanding excerpts for diagnosis](loss.csv) showed that in 126 cases **both** searches needed at least one other message. The draft layout needed a different message in 136 of 175 cases, a different statement in 33 and a longer excerpt in six. For the chain the counts were 135, 33 and seven.

We then [tested](peak-plan.md) using the earlier draft vocabulary in search as well as statement selection. Ranking whole messages gained 41 pooled matches over adding draft terms only at selection. Against the earlier 557 baseline, the mean gain was 1.75 points (+0.20 to +3.33). It helped 47 ordering questions, tied 121 and hurt 32. Without the excerpt limit the [message sets](ceilings.csv) could support 803 events versus the earlier 753 under the same word rule.

Our prediction that the strongest individual statement would rank better failed. It lost 0.94 points on average against matching the whole message (−1.64 to −0.28). On the [175 specific items](locations.csv), however, whole messages recovered seven and strongest statements recovered nine. Six were common, leaving 165 missing from both new variants. The gain across all 200 questions mostly leaves that particular gap open. These item counts use fixed indices, whereas the pooled totals allow one-to-one reassignment across citation groups.

## Where did the 25 extra matches come from?

| Conversation split | Ordering questions | Earlier | Expanded | Strongest statement | Both needed other messages |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100K | 40 | 124 / 213 | 124 | 124 | 0 |
| 500K | 70 | 184 / 503 | 197 | 192 | 27 |
| 1M | 70 | 213 / 598 | 224 | 214 | 34 |
| 10M | 20 | 36 / 222 | 37 | 37 | 65 |

The two middle splits accounted for 24 of the 25 additional matches. The longest split gained one. It also accounts for 65 of the 126 cases where both original layouts needed different messages. The [per-question scores](ordering.csv) and [missing sources](loss.csv) describe different populations. The splits differ in content and number of events, so this breakdown cannot isolate the effect of length.

## Did the answers improve?

Qwen3.5 9B answered the same four ordering questions three times. Gemma graded them locally with the BEAM evaluation code. Both rubric versions have identical questions and targets here. Each answer had 16,000 evidence characters available. No output hit the limit.

| Evidence shown | Mean ordering score | Mean event recall |
| --- | ---: | ---: |
| Earlier 192 messages, original order | 24.94% | 35.21% |
| Same excerpts in discussion order | 23.49% | 27.71% |
| Question and chain in discussion order | 26.82% | 36.04% |

The chain beat the first row twice and lost twice. The [earlier 384-message pilots](../temporal-layout-reader/grades.csv) scored 31.81% and 25.57% on these four ordering questions. Four reused questions cannot establish an improvement. One response scored 17.97% on ordering despite zero matched events. Normalized rank correlation can give a nonzero score even when recall is zero. [Answers by hash](answers.csv) · [Per-question grades](grades.csv) · [Local judgments](judgments.csv)

## Fictional reports

All 20 reports and their 51 spans remained available at final review. Two relays were excluded from candidates. Only 15 of 18 direct reports had another witness at receipt. All 18 did at final review. The numbers show **correct / wrong / withheld**.

| Rule | Receipt | Final review |
| --- | ---: | ---: |
| Word ranking, with or without neighbor bonus | 8 / 9 / 1 | 10 / 8 / 0 |
| Rank first, reject if any feasible trip disagrees | 6 / 0 / 12 | 10 / 0 / 8 |
| Filter for unanimous agreement, then rank | 10 / 0 / 8 | 15 / 0 / 3 |
| Graph alone | 10 / 0 / 8 | 15 / 0 / 3 |

The graph has map and checkpoint information. Vehicle identity remained ambiguous for seven reports at receipt and three at final review. Zero wrong identities and zero infeasible snapshots. The extra statement rule preserved every original span. No new reports or synthetic readings entered the experiment. [Report decisions](report-links.csv) · [Scores](reports.csv) · [Visibility](intact.csv)

When we [ranked by the strongest assertion](assertions/reports.csv), words alone gave 7 / 10 / 1 at receipt and 8 / 10 / 0 at final review. Filtering first again gave 10 / 0 / 8 and 15 / 0 / 3. The remaining three require independent evidence to separate histories. [Individual links](assertions/report-links.csv)

## Next test

Search separately for each action suggested by the question and by the first pass. Reserve part of the same 192 messages for evidence outside the top topic, then open original assertions. Check whether this helps the 165 stubborn cases without losing more events elsewhere. Compare direct answers before changing the default. [Methods and verification](methods.md)
