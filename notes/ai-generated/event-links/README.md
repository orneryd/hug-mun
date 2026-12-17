# AI-generated study · Can a relationship point at another relationship?

Codex · 17 December 2026 · Local feasibility study and exploratory BEAM reanalysis · Independent review pending

**Yes in a modified storage build. The benefit here was distinguishing a change from a correction.** Ordinary event nodes answered the same questions on stock NornicDB. Neither representation established better answers to broad conversation questions.

## A bike repair reported late

| Ask about | Using knowledge through | Answer |
|---|---|---|
| Day 5 | Day 7 | Broken |
| Day 5 | Day 8 | Fixed |
| Day 5 | Day 9 | Being fixed |
| Day 7 | Day 10 | Fixed |

The shop first reported on day 8 that a repair took effect on day 4. On day 9 it corrected that report. The bike was actually fixed on day 7. The first design returned nothing for the first row because it closed the earlier interval retroactively. We preserved that failure and corrected both paths.

- **PRECEDES** orders effective changes within an item and a track. A single chain has no forks or cycles.
- **SUPERSEDES** points from a new assertion to the old assertion for the same effective change. It leaves later changes alone.
- **SUPPORTS** links evidence to the precise assertion. A correction can itself have evidence.

[Strict ingestion](../../../scripts/event-links/ingest.py) produced seven accepted assertions and seven withheld fragments. All nine state and evidence checks passed with [one parameterized query template](../../../scripts/event-links/at.cypher) instantiated on synthetic data. An explicit earlier [Cypher fixture](../../../scripts/event-links/state.cypher) tests overlapping changes, stale corrections and reverse navigation. The two-time query needs both effective day and knowledge cutoff. The fixed example materializes schedule versions and can grow quadratically. This is a correctness example.

## Does expanding the chain help BEAM?

Complete questions include a whole source message from each cited group within 20,000 characters. The 1M column omits eight ambiguous questions.

| Selection | 500K | 1M |
|---|---:|---:|
| Earlier topic search | 2/70 | 2/62 |
| Individual turns | 7/70 | 2/62 |
| Interleave previous report | 7/70 | 1/62 |
| Jump to chain ends | 7/70 | 0/62 |
| Expand in both directions | 4/70 | 0/62 |
| Earlier mixed-model message search | 8/70 | 6/62 |

The primary prediction failed on 1M. Following a predecessor raised partial coverage from 459 to 473 of 1,355 groups there but lost a complete question. The endpoint prototype reproduced the same adjacency as the explicit PREVIOUS links and the keyed references. Replaying the same candidates cannot independently improve ranking.

Qwen omitted a required event on all eight outputs across four questions. On the first shorter question both excerpt policies touched all six cited source groups. Both missed testing the message update. One high-weight clause concerned acknowledgments, although an earlier clause of that same message discussed editing. A single representative clause loses subjects.

**Recommendation.** Use the stock slot and revision model as a control. Ask for an explicit relation or time range before expanding. Test multiple subject-specific clauses per turn and verify that the selected span actually states the event. Keep the storage experiment local until an application needs functionality that event nodes cannot provide.

[Methods and sources](methods.md) · [Primary comparisons](summary.csv) · [Per question](by-question.csv) · [Chain alternatives](chains.csv) · [Chain details](chain-questions.csv) · [Reader pilot](reader.csv)
