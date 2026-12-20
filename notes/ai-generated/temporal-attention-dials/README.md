# AI-generated study · Does learning from the graph improve retrieval?

Codex · 19 December 2026 · Exposed development data · Independent review pending

**The Heimdall plugin learned from database writes. Turning off its attention term improved retrieval.** On identical native search lists, the ranker found the annotated source and a compatible day 118 times without attention and 103 times with attention. Native search alone found 98. The existing event selector still led with 121.

**Recommendation** · Keep the selector. The simpler ranker is worth testing as a second opinion. Keep attention experimental. The [component test](ablation.md) was added after the initial comparison.

These are retrieval checks on 200 BEAM temporal questions. Each question needs two events. Five questions lack a mapped pair, leaving 390 scorable endpoints. This study carries forward the same windows of up to 24 turns and 16,000 characters. It provides no new official BEAM score.

## What ran

1. A [Heimdall subsystem](../../../evidence/attention/index.go) listened for node and relationship creates during an isolated import. It joined 2,414 action records to 2,414 source records through 2,414 evidence links. Their order of arrival did not matter.
2. The [trainer](../../../evidence/attention/train.go) hid one field and tried to match the remaining fields to the original record among nine. It could train on 1,459 records. It learned how to weight action, subject matter and actor. It did not see correct answers.
3. At question time, NornicDB combined word and vector matches. A [second-stage ranker](../../../scripts/ledger-first/native-attention.patch) reordered its first five results using those weights. The database still owns fusion. A separate [Cypher experiment](../../../evidence/dials/main.go) used four rankings and checked that each original passage could be retrieved.
4. Only the established evidence checks could authorize an answer. No ranking score changed a fact.

The host registered the subsystem and supplied one scoped storage engine. Training ran once at the import boundary. The native search experiment replayed the matching frozen coefficients in a separate process. Continuous learning, updates, deletes, durable restart and production latency remain open.

## Which selection worked?

| First choice | Choices made / 390 | Correct source and day / 390 | Both ends / 195 |
| --- | ---: | ---: | ---: |
| Existing event selector | 270 | 121 | 36 |
| Pooled vectors | 322 | 85 | 12 |
| Four-channel RRF | 354 | 108 | 23 |
| Same list, linear ranker | 355 | 107 | 23 |
| Same list, synthetic attention | 355 | 106 | 23 |
| Same list, source-adapted attention | 351 | 111 | 25 |
| Native BM25 and vector RRF | 352 | 98 | 21 |
| Same native list, attention term disabled | 352 | 118 | 29 |
| Same native list, adapted ranker | 352 | 103 | 21 |

[Selections and counts](results/scores.csv) · [Attention on and off](results/ablation-scores.csv) · [Paired comparisons](results/paired.csv) · [Methods and sources](methods.md)

On native lists, the adapted ranker gained 24 and lost 19. The 95% interval for the difference spans −1.81 to +4.38 percentage points. Its extra features include the earlier choice and temporal role, so this comparison cannot isolate the attention term. On four-channel lists, adapting the synthetic model gained 11 and lost six, with an interval of −0.52 to +3.30 points. The four-channel shortlist differs from native search.

## When the first choice is missing

There were 120 empty slots. Filling them from either native method added 104 suggestions. **Only 17 of the 104 matched the annotated source and day.** Native search reached 40 complete pairs. Attention reached 41. These are possible leads for a reader, with 87 misses for each method.

A [stricter rule](../../../scripts/ledger-first/dial_gate.py) required a compatible action, actor and object. Of the earlier [32 possible pooled gains](../temporal-activity-action/results/overlap.csv), 15 were empty slots. Six shared the action. None had an explicit matching participant. Five of those six shared a pronoun and one lacked a question actor. See the [filter counts](results/funnel.csv) and [actor categories](results/participants.csv).

An exploratory [speaker check](speaker-plan.md) treated unquoted first-person singular references as belonging to the conversation's user. Pooled retrieval gained three matches and three misses. Native attention gained two and missed three. Both retained all existing choices. Both stayed at 36 complete pairs and [zero new candidates met the time gate](results/speaker.csv). The rule uses a short list of reporting cues and a single-user assumption. It cannot resolve arbitrary quoted speakers.

## Verified answers and fictional reports

For [original and corrected-v1 BEAM](../temporal-activity-action/results/calendar.csv), the unchanged answer path got 2 of 150 expanded duration checks right, withheld 148 and returned zero wrong durations. The strict view got 1 of 121 right and withheld 120. The two views share the same retrieval inputs. These numbers measure the existing verifier with no new promotions.

At receipt and at final review, both native methods [identified four explicit maneuvers](results/motion-scores.csv), made zero false positive calls and withheld 16 of 20. A shared literal detector had already screened for movement. These decisions use the report alone, so later evidence cannot improve them. Two relays were excluded from the [vehicle task](../temporal-activity-action/results/reports.csv). On 18 independent reports, correct vehicle assignments went from 5 to 10, ambiguous cases from 11 to 6, unknowns stayed at 2 and withheld cases fell from 13 to 8. There were no wrong assignments or conflicts.

## Next test

For each proposed event, retain the exact actor span, its speaker, the action predicate and the date cue together. Test whether the date describes that action, a deadline or a report of someone else's action. Include a held-out contrast set where the same pronoun occurs under different speakers. Require an increase in supported complete pairs before changing the default search path.
