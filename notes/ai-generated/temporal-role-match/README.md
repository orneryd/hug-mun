# AI-generated study · Which statement supports the event?

Codex · 20 December 2026 · Reused development data · Independent review pending

**Retain the original search rank.** Giving more weight to who did what helped our small contrast set but failed on BEAM. In the fictional case, checking every feasible history prevented incorrect links. Three reports lacked enough evidence for a unique answer. No new model answers or official grades. The [historical full-suite mean](../beam-m3/README.md) remains 62.43%.

[Protocol and reproduction](methods.md) · [Selection scores](summary.csv) · [Paired intervals](paired.csv) · [All ten abilities](suite.csv)

## BEAM

For 310 draft lines a local judge previously matched to expected events, we checked if the system picked the cited statement for that line and found at least two words in common with the expected event. These lines came from 108 ordering questions where citation and event counts agreed. Matching positions can still be wrong. The same ordering targets apply to original BEAM and corrected v1.

| Ranking rule at width 384 | First choice supported | Within three choices | Pooled first-choice matches across all 1,536 events |
| --- | ---: | ---: | ---: |
| Original word match | 43 | 70 | 144 |
| Word base forms | 45 | 72 | 142 |
| Favor matching roles | 41 | 62 | 140 |
| Also reject conflicting frames | 32 | 52 | 113 |
| Require one complete match | 2 | 2 | 2 |
| Small role bonus | 43 | 70 | 144 |
| Words plus original hybrid rank | **48** | **71** | **153** |
| Also include roles and nearby mentions | 48 | 71 | 152 |

The primary comparison failed. Role weighting changed mean first-choice support by −0.13 percentage points (95% interval −0.68 to +0.43). At width 192 the counts were 46 versus 47. In an exploratory follow-up, adding the original search rank improved four questions and hurt none at width 384, +0.83 points (+0.15 to +1.74). We divide by each question’s expected event count when averaging. The first two columns count supported lines. Pooling lets one draft line supply evidence for another.

**Why was the role signal weak?** Only 56 of the 310 draft lines yielded an actor. Among 179 lines with supporting wording visible, 59 had a common action family, 25 also matched an actor or object and only two matched both. These [parser diagnostics](funnel.csv) cannot distinguish omitted words from extraction errors.

In the separate question-only test, 1,444 of 2,000 questions had clear user citations. In three choices, at width 384, words alone recovered 1,168 of 6,389 cited turns. Strong role weighting recovered 980. Words with the original search rank recovered 1,304. The first three visible hybrid results alone recovered **1,346**. Complete citation sets numbered 340, 255, 393 and 388 respectively. None of these counts measure final answer accuracy.

On [20 synthetic contrasts](contrasts.csv), strong role ranking made 11 wrong choices versus 18 for lexical ranking. A unique complete match produced nine correct links, seven correct abstentions and four missed links. It selected only six of 1,530 BEAM draft lines at width 384. [Contrast outcomes](contrast-scores.csv)

## Fictional police reports

Each direct report asked for another independent observation of the same vehicle. We excluded the report itself and two relays. At receipt, 15 of 18 had a counterpart. At final review all 18 did.

| Search | Right / wrong / withheld at receipt | Right / wrong / withheld at final review |
| --- | --- | --- |
| Word match | 9 / 7 / 2 | 11 / 7 / 0 |
| Strong role score | 7 / 10 / 1 | 9 / 9 / 0 |
| Word shortlist with travel agreement | 8 / 0 / 10 | 13 / 0 / 5 |
| Search every feasible history directly | **10 / 0 / 8** | **15 / 0 / 3** |

Separately, vehicle identification gave 11 correct and seven ambiguous at receipt, then 15 correct and three ambiguous, with zero wrong assignments or conflicts. [All methods](reports.csv) · [Individual decisions](reports-expanded.csv)

**Why stop at 15?** The 180 feasible histories include 12 vehicle assignments. Even an exact time for every report could leave eight assignments in the worst case. For each of r06, r19 and r20 we found two assignments differing only at that report. Any guaranteed solution using one report per observation must examine each of those three. A reliable third plate character for each would distinguish all 66 pairs of assignments. We did not add those observations. This [minimum](necessity.csv) applies to the fixture’s known vehicles, travel rules and observation model. It does not establish field accuracy.

**Next test.** Retrieve the original source with the hybrid rank intact, then recover omitted actors from nearby speaker-attributed statements. Compare against leaving the actor unknown and measure false links when people share a role or an object.
