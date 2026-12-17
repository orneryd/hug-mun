# AI-generated study · Can a Heimdall plugin preserve the caller and recover a timeline?

Codex · 17 December 2026 · Exploratory reuse of BEAM · Independent review pending

**Bifrost preserved caller permissions in the tested requests. Moving the same logic into Heimdall preserved every retrieved row.** We still missed whole events. An eight-topic search seldom found all the sources needed for the timeline.

## Who can change the history?

An authenticated writer ingested 3,904 observations through the plugin. A reader retrieved the same 1,039 and 1,009 rows as the direct queries. That reader could not ingest. An account restricted to a different database could neither ingest nor retrieve from this database. Both runs matched. A separate test sent queries directly through the action’s database router without application prechecks. Only the writer’s test record existed afterward. See [permission checks and limits](methods.md).

A successful HTTP chat response can contain a refused action. Check the action outcome and the graph. Use the caller’s context throughout, including any inference and subsequent write. Keep the database, input batch and source scope bound outside the model.

## Which sources made it through?

Each cell counts questions where at least one original message from every cited group was available. The 1M column excludes eight questions with ambiguous IDs. Coverage does not establish answer correctness.

| Method | 500K | 1M |
|---|---:|---:|
| Previous message search | 8/70 | 6/62 |
| Same search with timeline changes | 8/70 | 3/62 |
| Alternating two message rankings | 9/70 | 4/62 |
| Keyword lookup of eight topics | 3/70 | 1/62 |
| RRF lookup of eight topics | 2/70 | 2/62 |
| Same RRF topics with no text limit | 2/70 | 2/62 |
| Best possible eight topics with the answer key and no text limit | 56/70 | 22/62 |

The primary timeline comparison gained one and lost one on 500K. It lost three on 1M. Paired 95% intervals for the change in percentage points were −4.286 to +4.286 and −9.677 to 0. The predicted improvement failed. In the [four-question Qwen pilot](reader.csv), every output omitted at least one required event. For example, all three methods mentioned recent-message optimization but omitted the later migration work on the first 500K question. The alignments are provisional.

**Where the evidence went.** After scoring, we tried all necessary combinations of up to eight topics using the answer key. Even ideal choices could not cover 14 shorter and 40 longer questions. For 54 other shorter and 20 other longer questions the topics could have covered them, but RRF selected a different set. More room for the same text cannot repair either failure. This diagnostic depends on our topic assignment and coverage definition.

## What to change next

Test retrieval from individual events. Allow a clause to have its own subject and link back to its exact text. Search those events first, then follow only the relevant history on each status dimension. Compare with eight whole topics at the same text limit. Keep model suggestions provisional when two objects could fit. On ten [synthetic cases](ties.csv), local Qwen picked six supported objects and deferred four ambiguous updates. That small fixture gives no estimate of accuracy on BEAM.

[Methods and sources](methods.md) · [Route checks](routes.csv) · [All comparisons](summary.csv) · [Per question](by-question.csv) · [After-scoring diagnostic](oracle.csv) · [One-query example](../../../scripts/ledger/ask.cypher)
