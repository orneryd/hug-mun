# AI-generated study · Do temporal links improve answers?

Codex · 17 December 2026 · Eight previously studied BEAM conversations · Independent review pending

**Keep hybrid as the baseline.** Following links found more evidence, but neither expansion improved total answer credit. The [bike example](history.jsonl) shows a different result. Given reliable dates and explicit corrections, a single query recovers the state known at the time.

[Try the timeline and compare answers](index.html) · [Methods and reproduction](methods.md) · [Per-question results](mock.csv) · [Paired estimates](summary.json)

| Evidence for Qwen 35B | Updates / 16 | Ordering / 16 | Total / 32 | Full credit | Mean input tokens |
|---|---:|---:|---:|---:|---:|
| [Hybrid excerpts, prior run](../ledger-clauses/mock.csv) | 13 | 2.5 | **15.5** | 12 | 4,117 |
| Direct matching clauses | 11 | 2.5 | 13.5 | 11 | 3,232 |
| Nearby clauses first | 10.5 | 3 | 13.5 | 9 | 4,063 |
| Across messages only | 11 | 2.5 | 13.5 | 9 | 3,872 |

All methods had the same per-question token ceiling and a 16,000-character evidence cap. The three fresh conditions shared 2,945 direct clauses. Nearby added 1,220 adjacent clauses and 15 mention links. Those links fit on just one question, motivating a [separate test](cross-plan.md). Across added 725 mentions from other messages on 30 questions.

- **Nearby vs direct** improved 5 answers, tied 23 and hurt 4. Half a point gained on ordering canceled half a point lost on updates. The 95% interval for the overall difference spans −12.50 to +12.50 percentage points.
- **Across vs direct** improved 4, tied 25 and hurt 3. The interval spans −10.94 to +10.94 points. The ties in total score do not establish equivalence.

Local Gemma graded each answer independently for zero, half or full credit. This is an exploratory mock with only two conversations per split. No paid calls or official BEAM scoring. All 96 records met their token limits with valid grades and no truncations. Two questions produced identical inputs across all three methods. The primary pair was run twice on those inputs with identical answers and grades. Across reused the matching records. Each server handled 94 fresh calls covering 92 distinct requests.

## What the links recovered

We ingested [100 conversations](stores.csv) containing 163,559 user messages and 806,668 extracted observations. Each observation points back to the exact words. The graph contains 643,109 next-clause links, 163,459 next-report links and 329,742 next-mention links.

The [400-question audit](coverage.csv) used a 16,000-character cap alone. It checks for cited messages and numbers. It gives no credit for answering a question.

| Evidence present | Direct | Nearby | Across |
|---|---:|---:|---:|
| Cited ordering groups out of 2,590 | 766 | 851 | **907** |
| Ordering questions with every group out of 191 | 11 | 14 | **15** |
| Updated source present out of 180 | 175 | 177 | 177 |
| All checked numbers present out of 164 | 143 | **157** | 143 |

Across increased ordering group coverage by 5.44 percentage points (paired 95% interval 4.45 to 6.54). Nearby raised numeric coverage by 8.54 points (4.73 to 12.87). On the [actual reader prompts](reader-coverage.csv), the groups reached were 61, 61 and 64 of 279 respectively. All three included the checked numbers on the same 10 of 13 eligible updates. The larger evidence gains barely appeared in this small trial.

## Can a longer chain solve ordering?

[Removing the prompt limit](depth.csv) and following the same target repeatedly reached 911 groups in one step, 975 in two, 1,063 in four and 1,336 at any distance. Even unlimited traversal covered every cited group for only 28 of 191 questions.

All 2,590 eligible groups had a message with at least one parsed clause. Of the 1,254 groups still out of reach, **853** had a message connected to another mention somewhere, but its chain was unreachable from the search hits. The other **401** lacked even that connection or a direct hit. A represented message can still be missing the relevant event. This check cannot separate poor starting hits from weak target extraction or ambiguous names.

## How the bike example works

The [controlled history](../../../evidence/chainprobe/bike.jsonl) uses verified changes. PRECEDES orders changes to one property of one object. SUPERSEDES corrects a report about a particular change. Both keep their supporting words. [One Cypher query](../../../evidence/chainprobe/state.cypher) answers what was true on a day according to reports available at a chosen cutoff.

Ask about day 5. By day 7, the answer was **broken**. A late report on day 8 said **fixed**. A correction on day 9 said **under repair**. A separate repair effective on day 7 still stands. [Recorded outputs](history.jsonl) and [regression tests](../../../evidence/chainprobe/main_test.go) cover this distinction.

BEAM lacks this trusted input channel. Its links record who mentioned what and in which order. The model never received an inferred repair date as a fact. Ordinary nodes and relationships handled both paths on stock NornicDB. The [earlier edge-target experiment](../event-links/README.md) remains separate.

## Next test

Keep the same question, search positions and token cap. Compare literal targets with a small set of proposed aliases tied to an owner and object. For example, link “my bicycle” and “my bike” only when identity is supported. Include two bikes with different owners as a negative control. Measure false joins as well as recovered evidence, then check answers on separate conversations. Keep inferred identities tentative and preserve citations. The observed gap warrants a test in Hug-Mun before adding a database primitive.
