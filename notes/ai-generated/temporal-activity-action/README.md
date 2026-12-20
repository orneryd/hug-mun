# AI-generated results · Did they join, attend or organize?

Codex · 19 December 2026 · 200 exposed BEAM temporal questions and 20 fictional reports · Independent review pending

**Checking the verb blocked a wrong match. It also dropped a good one.** We verified no additional dates. Field vectors found useful alternative passages, but replacing the current selection with their first choices would lose more correct passages than it gained.

[Protocol](protocol.md) · [Vector addendum](vector-plan.md) · [Methods, sources and replay](methods.md) · [Lean theorem inventory](activity-action.txt)

## Separating the activity from the action

A league is an activity someone can join. A match is something they can attend. We let a topic match find either passage, then checked the specific action before accepting evidence.

| Policy | Earlier wrong alternatives still proposed | Fixed selections passing identity and matching source and day |
| --- | ---: | ---: |
| Broad action family | 3 | 40 |
| Finer action | 2 | 39 |
| Also fill missing actions from another extraction | 2 | 39 |
| Also require actor and object terms | 0 | 20 |

[Candidate decisions](results/matches.csv) · [Identity counts](results/identity.csv). These are intermediate checks. None of the three previously wrong alternatives became answers. The finer action rejected the league substitution in 1M-29-1. It also rejected [“meeting” versus “met”](results/lost.csv) in 1M-12-1. The older rule explicitly recognized that irregular form. The backup reading recovered none of the 72 previously exposed misses. The strict version discarded half of the 40 useful matches.

All four versions [retained nine verified matches out of 390 mapped endpoints](results/summary.csv), zero verified misses and two fully verified questions out of 195 mapped questions. The nine were fixed. Only four would independently pass the finer identity check with actor and object requirements, and two also passed its unique direct evidence check. The [paired differences](results/paired.csv) in verified results were zero.

The [original and corrected-v1 views](results/calendar.csv) each scored two right, zero wrong and 148 withheld under the expanded local duration grammar. The strict grammar scored one right, zero wrong and 120 withheld. It excluded one returned answer. We kept the same retrieved messages, at most 24 turns and 16,000 characters. No official judge or full-suite rerun.

## Matrix math at ingestion

Think of three fields in one statement. The activity is a league, the verb is joined and the participant is the speaker. We embedded each field and tested whether mixing their vectors before a question arrives makes the right passage easier to find.

| First choice within the same context | Source and day / 390 | Both endpoints / 195 |
| --- | ---: | ---: |
| Existing selection for comparison | 121 | 36 |
| Pool the three field vectors | 85 | 12 |
| Compare corresponding fields | 76 | 10 |
| Mix fields first with fixed attention | 77 | 10 |

[Rank scores](results/rank-scores.csv) · [Paired uncertainty](results/rank-paired.csv). Attention changed 50 choices relative to separate fields, gaining seven matches and losing six. The observed change was +0.26 percentage points with a conversation bootstrap interval from −1.54 to +2.04. A reliable improvement was not established. The existing selector uses other signals. Only the three vector variants share the same inputs and scoring setup.

A post-hoc field count found 919 of 2,414 masked windows with none of these three fields, 36 with one, 287 with two and 1,172 with three. Only the last group offered a choice between two other fields. Empty windows could not enter the vector ranking. This experiment uses archived text pointers and fixed attention. It does not test a trained transformer or a raw-text encoder over complete turns.

The [exploratory overlap](results/overlap.csv) is more useful. Pooling found 32 matches the existing selector missed. Taking whichever vector variant was right raised that to 36. The existing selector alone found another 65 that all three missed. An oracle choosing the right method could reach 157/390 from those four choices. **157 is a ceiling for this candidate set, not an achieved score.** Attention contributed no unique match beyond the other three methods.

## Fictional reports

| Vehicle policy | Correct at receipt → final | Ambiguous | Unknown | Withheld |
| --- | ---: | ---: | ---: | ---: |
| Allow broad motion links for lookup | 5 → 10 | 11 → 6 | 2 → 2 | 13 → 8 |
| Require identical maneuvers for motion links | 5 → 9 | 11 → 7 | 2 → 2 | 13 → 9 |

[Vehicle results](results/reports.csv) cover 18 observations, excluding two relays. Both policies had zero wrong assignments and zero conflicts. Insisting on the same verb lost a useful connection between r01 and r05.

For [literal maneuver questions](results/motion-scores.csv), the broad control treated all three maneuver labels as equivalent. It made eight false assertions across 60 checks at each cutoff. The specific rule and all three vector variants each recognized the four positives without a false assertion. The shared detector had already screened for direct movement phrases. This small, visible fixture cannot establish general language understanding.

## Next test

Keep the existing selector and add one pooled candidate per endpoint. Teach a selector to distinguish grammatical variants such as “met” and “meeting” from different event roles such as “joined” and “attended.” Require source evidence for the date and participant. Measure how many of the 32 potential gains survive, how many existing matches are displaced and whether any new complete answers pass verification. Freeze that comparison and include unseen contrast cases.
