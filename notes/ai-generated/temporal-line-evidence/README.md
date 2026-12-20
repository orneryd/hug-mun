# AI-generated study · Do smaller claims make events easier to recognize?

Codex · 20 December 2026 · BEAM development data and fictional witnesses · Independent review pending

**Keep the parent report and the original answer.** Adding quoted topics and splitting clauses did not produce a reliable recall gain. The mock judge accepted too many unrelated matches to guide deployment. A useful result came from the fictional case. Retaining a vague observation recovered 12 time comparisons. Restoring plate evidence from other sentences recovered two vehicle identities at final review.

[Protocol, sources, code and verification](methods.md) · [Historical BEAM grades](../beam-m3/README.md)

## What changed?

We kept the order of 1,530 draft lines on 200 ordering questions. The previous Qwen pass supplied 1,163 tentative source choices. Of these, 469 passed the qualification and role filter. We added an exact noun phrase to 157 lines when it shared a term and supplied additional information. We also tested 191 extra clause boundaries. The full population was routed by question alone before examining the task labels. Both BEAM versions have the same ordering targets.

| Local comparison | Matched / 1,536 | Mean recall | Mean precision | Mean normalized order |
| --- | ---: | ---: | ---: | ---: |
| Original draft | 840 | 55.91% | 56.31% | 39.16% |
| Quoted context | 845 | 56.06% | 56.46% | 38.78% |
| Split clauses | 844 | 55.95% | 51.79% | 37.72% |
| Both | 848 | 56.08% | 51.88% | 37.54% |
| Different conversation | 571 | 37.75% | 41.08% | 32.49% |

For both changes together the paired 95% interval for recall was −1.52 to +1.84 percentage points. Order fell 1.63 points (−3.11 to −0.16). None of the 200 questions had perfect matches and order under this mock. The 62.43% historical suite mean remains unchanged. Replaying the [150 numeric controls](../temporal-operation-router/numeric.csv) preserved 4 right, 4 wrong and 142 withheld on original versus 5 right, 3 wrong and 142 withheld on corrected v1 with the reserve route. The full 2,000-question check covered existing retrieval controls. No new answers were generated for the other nine abilities.

[By split](summary.csv) · [Paired intervals](paired.csv) · [Per question](events.csv) · [Judgments](judgments.csv) · [Subject variation](extra.csv)

## One grammar fix with little reach

The split “Mara arrived and” / “paid for the bike” loses its actor. A restricted follow-up produced “Mara arrived” / “Mara paid for the bike.” In a separate test, “Mara arrived and Sasha paid for the bike” kept Sasha as payer. Multiple people and unresolved pronouns did not authorize substituting a name. On the actual drafts the rule found **zero** safe subjects to copy. It removed five conjunctions from four questions with explicit subjects. Mean recall was unchanged. No fictional report needed this edit.

## Where to look for missing evidence

Of 1,536 expected events, 1,387 shared at least two terms and half their content vocabulary with a single indexed assertion. With a stricter three-quarters threshold, that fell to 873. Original user excerpts matched 781 and 330 respectively. The second retrieval’s compact excerpts matched 979 and 380. These are lexical indicators across different units and lengths. They can mistake related topics for the same event.

On the half-vocabulary test, **349** items matched a user excerpt but no individual draft line. Another view found 202 items matching the whole answer but no line. The sets can overlap. Of the 530 whole-answer positives missed by the historical pair judge, 92 met this latter condition. Dispersed wording can only explain part of the discrepancy under this test.

[Stage counts](stages.csv) · [Distinct matches per question](capacity.csv)

## Fictional witnesses

Two relays stayed outside the 18 direct reports. The table counts correct vehicle identifications and correct observation comparisons. Each remaining decision was withheld. There were no wrong answers or conflicting histories under these assumptions.

| Evidence available | Vehicles at receipt / final | Order at receipt / final |
| --- | ---: | ---: |
| Fragment with place and clock | 8 / 13 | 132 / 132 |
| Same plus the vague sighting | 8 / 13 | 144 / 144 |
| Reconnect fragments, exclude vague sighting | 11 / 15 | 132 / 132 |
| Reconnect and keep the vague sighting | 11 / 15 | 144 / 144 |

Only two of 15 decoded partial plates had every known part literally visible in the clock fragment. When all clauses were linked, seven then three vehicle identities remained ambiguous, with nine of 153 comparisons unresolved. The vague report lacked a precise clock but retained a range narrowed by earlier evidence. We reused the existing extractions, assumed known vehicles and travel limits and added no confirmations. The separate movement control retained four true positives and 16 abstentions at both cutoffs.

[Report counts](reports.csv) · [Fragments](fragments.csv) · [Primary assignments](vehicles.csv) · [Clock controls](clock-vehicles.csv)

## Can we trust the mock judge?

On the same drafts Gemma’s shuffled menu reproduced only **56 of 224** exact historical line-to-reference matches. Its selections for different conversations were also frequent. The mock and historical prompts and comparison procedures differ. Neither supplies a human truth key.

**A separate one-pair test was much more promising.** Gemma read the original yes/no prompt with one reference and one line in isolation. We used only the 119 questions where the historical judge had at least one match.

| Selected pair type | Gemma said yes | Gemma said no | Yes rate with 95% interval |
| --- | ---: | ---: | ---: |
| Historically accepted | 221 | 3 | 98.66% (96.93–100.00) |
| Historically rejected, same question | 26 | 198 | 11.61% (7.73–15.79) |
| Different conversation | 4 | 220 | 1.79% (0.42–3.64) |

There were 672 unique checks and no format failures. Agreement with past decisions was 419/448. The menu control measured the share of items that matched **any** available line. The single-pair control measures one proposed match. These percentages cannot be subtracted to estimate the effect of batching. This sample excludes 81 questions with no historical matches. It cannot establish a new benchmark score.

[Calibration outcomes](pair-results.csv) · [Decisions](pair-choices.csv) · [Calibration plan](pair-plan.md)

**Next test.** Replay the original greedy pairing loop with local Gemma on all 200 ordering questions, including those with no prior matches. Compare the exact historical drafts with the source-linked variants. Count changes in false matches as the candidate list grows. Keep the graph links and qualification flags through answer construction. The evidence currently favors improving the reader and evaluator in Hug-Mun before changing NornicDB.
