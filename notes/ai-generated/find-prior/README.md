# Can a late report correct the right part of a timeline?

AI-generated engineering study · Codex · 20 December 2026 · Reused development data · Independent review pending

**Check which period the report can change before ranking candidate records.** This recovered two missed corrections in a controlled test. On BEAM, linking reports by similarity still missed more pairs than ordinary search. The two tests measure different steps. Only the controlled test attempted corrections.

[Admission protocol](amendments.md) · [Retrieval protocol](plan.md) · [Exploratory follow-up](dual/plan.md) · [Methods and replay](methods.md)

## What changed in the database

A report received January 15 said the bike had been paused for January 5 and 6. The bike had already been marked ready on January 8. The first write failed because the proposed period overlapped an existing one. After review we kept two versions. Dates below include the first day and exclude the last.

| Report history | Jan 4 to 5 | Jan 5 to 7 | Jan 7 to 8 | Jan 8 to 31 |
|---|---|---|---|---|
| Original | Testing | Testing | Testing | Ready |
| After the late correction | Testing | Paused | Testing | Ready |

We removed the prior record ID used in the [first test](../constraint-ingest/README.md). Two adjacent periods both said “testing.” Searching all reports on the same subject and property picked the earlier period on two valid corrections. Requiring the expected value and full date containment before ranking fixed both. If two reports remain eligible, the decision stays on hold.

| Review policy | Valid changes accepted out of 4 | Invalid changes accepted out of 8 |
|---|---:|---:|
| [Broad search, always approve](broad.csv) | 2 | 0 |
| [Eligible periods, always approve](yes.csv) | 4 | 0 |
| [Eligible periods, local Qwen3 0.6B](review.csv) | 4 | 0 |
| [Eligible periods, always decline](no.csv) | 0 | 0 |

NornicDB rejected all 12 initial writes in the model arm, 11 temporal violations and one extra current pointer. We sent each to the local reviewer. **It approved all 12**, even a rumor and an inverted date range. The explicit rules did the work. The examples supply structured fields, including permission and correction intent. They cannot establish how well an importer extracts those fields from conversation.

Each rejected attempt, original report, incoming message, review and accepted correction link survived reopening. We checked each day from January 2 through 30 in every case. The current state remained ready. These are single-writer tests with one amendment per independent store. Crash recovery and concurrent edits remain untested.

## What happened on BEAM

We ran retrieval on all 2,000 questions. Of 200 knowledge updates, 180 had distinct identifiable user sources for the original and the update. A hit required at least one of each among the first two results.

| [Method](summary.csv) | Both sources | Updated source first with original second |
|---|---:|---:|
| Frozen hybrid search | 65 | 35 |
| Ordinary retrieval on expanded pool | 64 | 34 |
| Same two, newer report first | 64 | 64 |
| Guided retrieval over candidate links | 59 | 59 |
| [Guided retrieval with earlier and later neighbors](dual/summary.csv) | 57 | 57 |

Guided retrieval gained 9 pairs and lost 14 against ordinary retrieval. The net change was −2.78 percentage points with a descriptive 95% interval from −8.24 to +2.25. Sorting by report order is a useful control here. It cannot determine when an event happened or which account deserves trust.

**Where 121 guided misses came from** in the [primary run](pairs.csv)

- **22** lacked one or both sides in the expanded pool.
- **53** had both sources available but no link between them.
- **46** had a suitable link that did not win the first two positions.

At **32,000 characters**, complete user-source coverage stayed at **175/189** for updates and **1,209/1,444** overall on both original and corrected BEAM. Trying up to 24 ranked sources also left those counts unchanged. A source counts if any excerpt from it survives. These are retrieval measures. We did not generate answers or run the official judge.

## What happened on the fictional police reports

[One later report](relations.csv) narrowed the vehicle choices for four earlier reports. Guided retrieval returned that contributor together with each affected report in **4/4** cases. Ordinary retrieval returned **0/4**. The four improvements share one cause and the graph was constructed from the narrowing itself. This tests access to an explanation already found by the solver.

| [Vehicle decisions](vehicles.csv) | Correct | Wrong | Ambiguous and withheld | Conflicts |
|---|---:|---:|---:|---:|
| On receipt | 11/18 | 0 | 7 | 0 |
| After all independent reports | 15/18 | 0 | 3 | 0 |

The decision sets exactly matched the earlier baseline without later registry observations. The links helped retrieve the reason for a change. They contributed no new identifications. Reports r06, r19 and r20 remain ambiguous.

## Next test

Start with the 53 pairs whose reports were retrieved but never connected. Test whether independently extracted subject, property and effective periods can link those reports without connecting repeated events incorrectly. Evaluate on the full development set with the same ordinary-search control. Keep the 46 ranking misses separate. A candidate link should grant access to evidence. Only an authorized, unambiguous review should change the timeline.
