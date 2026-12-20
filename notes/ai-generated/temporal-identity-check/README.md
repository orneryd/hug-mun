# AI-generated study · Can we tell which assertion describes the event?

Codex · 19 December 2026 · Reused development data · Independent review pending

**Keep the first ranked assertion as the comparison.** The new grammar ranking lost 20 matching pairs and recovered seven. Asking two other methods to agree before changing the first pick recovered four and lost three. That one-pair improvement left the number of correct checked answers unchanged. This is a temporal diagnostic. The [full-suite result](../beam-m3/README.md) is unchanged.

## Original assertion replay

The [original 24-turn run](../temporal-assertion-choice/README.md) reproduced exactly. On its shorter excerpts, example-free Qwen with checks returned 5 right, 1 wrong and 144 withheld on original BEAM. Corrected v1 accepted all six answers. Taking the first option gave 5 right and 4 wrong on original. The model reduced errors but selected fewer matching pairs, 41 versus 55 of 195. The four fictional maneuvers were recovered with no false positives. The extension below changes the passage selection and uses its own baseline.

## One statement per event

We split the conversations at ingestion and reused [Qwen’s example-free selections](../temporal-event-requery/methods.md). Each event gets its own choice or abstention. We tested whether looking for the same actor, action and object could help. The new parser saw placeholders for recognized dates. Qwen saw the original choices. Each view stayed within 16,000 characters.

| Selector in the recursive view | Source pairs / 195 | Original right / wrong / withheld | Corrected v1 right / wrong / withheld |
| --- | ---: | ---: | ---: |
| First ranked | 48 | 4 / 4 / 142 | 5 / 3 / 142 |
| Qwen alone | 31 | 3 / 2 / 145 | 4 / 1 / 145 |
| Grammar ranking | 35 | 5 / 6 / 139 | 6 / 5 / 139 |
| Two matching choices required | 40 | 4 / 3 / 143 | 5 / 2 / 143 |
| Keep first unless both others agree | 49 | 4 / 4 / 142 | 5 / 3 / 142 |

A pair requires two different statements from the cited turns, each with a single compatible calendar date. That can still select the wrong event. Checked answers require stronger date and role evidence. The 150 numeric questions use separate inclusion rules. On original BEAM, one of the grammar ranking’s five correct numbers lacked a matching source pair.

The paired 95% interval for the change in source matches against first choice was −11.28 to −2.06 percentage points for grammar ranking and −2.06 to +3.09 for keeping first on disagreement. In the other view the latter fell from 48 to 45. Agreement between readers of the same words cannot supply independent evidence.

[Selections](picks.csv) · [Source comparisons](sources.csv) · [Both rubrics](scores.csv) · [Vote comparisons](vote/sources.csv) · [Vote scores](vote/scores.csv)

## Where did the other pairs go?

| Test on the same 195 mapped questions | Remaining |
| --- | ---: |
| Both reference points contain one readable calendar day each | 150 |
| Both days appear in separate statements in the cited messages | 125 |
| Each statement contains just one date | 105 |
| Both statements fit the recursive retrieval view | 96 |
| Both survive the six choices per event | 76 |
| Qwen selects both | 31 |

Only 40 of the 105 had a qualifying pair with both years specified in those statements. Of the 45 outside the reference format, 22 had no readable day, 19 had one, one had multiple days in a point and three lacked exactly two points. This describes the calendar parser. It cannot establish that the questions are defective. Five of the original 200 questions lacked unique source mappings.

[Per-question audit](vote/ceiling.csv) · [Reference shapes](vote/shapes.csv)

## Why keep the original words?

“Mara asked Tara to repair the bicycle” passed the loose action and object test. It does not establish that Mara fixed the bike. Requiring the actor too rejected it, but left only two distinct pairs across 195 real questions, of which one matched. Searching all visible dated statements with grammar alone found 32 matches.

The [previous literal date test](../temporal-event-scope/README.md) gained six correct numbers and six errors over checked Qwen. Requiring action and object support removed all twelve. Requiring agreement on the selected statement kept four gains and one error. These are exploratory checks on known cases.

[Controlled contrasts](controls.csv) · [Twelve cases](twelve.csv) · [Voting follow-up](vote/twelve.csv)

## Fictional reports

At both receipt and later review, the grammar check recognized three of four maneuvers with zero false positives and 17 withheld. It missed [r05](../temporal-agreement/reports.csv), where a witness saw a hatchback weave. The voting rule with the original safeguards matched the existing four of four, with zero false positives and 16 withheld including both relays. Correct vehicle and maneuver together went from one at receipt to two later under voting, versus zero to one with the grammar check.

Among 18 first-hand reports the unchanged resolver identified 6 vehicles at receipt and 11 later. Ambiguous cases fell from 10 to 5, unknown stayed at 2 and total withholding fell from 12 to 7. No wrong vehicle or conflict appeared. Explicit times matched 6 of 18 at both cutoffs. Allowing bounded times matched 15 of 18, with no wrong or conflicting times. These are small synthetic controls.

[Motion](motion.csv) · [Vote decisions](vote/motion.csv) · [Identity with movement](vote/joint.csv) · [Time and identity](vote/clocks.csv) · [Methods and proof limits](methods.md)

## Next test

Separate questions about calendar days, durations, relative offsets and schedules before choosing an operation. Preserve a passage with several dates, then select one action and its own date within it. Require the exact supporting words. Measure wrong answers alongside newly recovered pairs. Use only the question and source material at prediction time.
