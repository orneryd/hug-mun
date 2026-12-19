# AI-generated study · Did it happen, or was it due?

Codex · 18 December 2026 · BEAM temporal development panel and fictional controls · Independent review pending

**The database kept deadlines separate from completions. Retrieval stayed tied at 55 of 195 mapped questions.** The rules blocked an incorrect completion but dropped useful evidence too. Keep original passages available when the importer is unsure.

## The example that motivated the test

[Control 11](../temporal-attachments/controls.json) says testing finished February 1, 2026, ahead of a February 8 deadline. Luna pointed to the word “finished” for both dates. The guard accepted the first link and rejected the second. A [separate follow-up](followup.md) used the explicit comparison and shared event anchor to recover the missing deadline. The year of that deadline stays open.

```text
               Testing
                  │
       ┌──────────┴──────────┐
    COMPLETED              DUE_BY
       │                     │
  2026-02-01          Feb 8, year unknown
  “finished”          “ahead of … deadline”
```

[Read back from NornicDB](coexist.csv) · The same rule added one deadline on the extra controls and zero on BEAM. A separate example had an audit both due and completed on the same day. Those two relationships coexist.

[History check](history.csv) · A schedule, decision and deadline alone produced no completion. NornicDB rejected overlapping versions of the same role from the same origin. Two origins giving different dates produced a dispute. A correction restored one answer. A historical read preserved the dispute.

## Did the answers get easier to find?

[Fresh Luna selections](scores.csv) · Each method saw the same 2,628 candidate appearances in identical order under a 16,000-character limit. Success here requires the right source turn and a compatible day for each endpoint. This measures evidence selection. We generated no final answers or new judge scores.

| Input | Correct first source / 390 | Both sources first / 195 | Both sources and days selected / 195 |
|---|---:|---:|---:|
| Passages | 215 | 77 | 55 |
| Passages + raw relations | 217 | 80 | 55 |
| Passages + checked relations | 214 | 77 | 55 |

Checked hints gained nine pairs and lost nine against plain passages. The paired 95% interval was −4.06 to +4.08 percentage points. The [earlier passage run](../temporal-hints/README.md) reached 58 pairs. The fresh passage-only run also fell to 55. We cannot attribute the difference between runs to the data model.

On the [same 12 questions](common.csv) with full dates selected by all three methods and simple numeric targets, plain passages matched 7 original and 9 corrected-v1 duration labels. Both versions with hints matched 8 original and 10 corrected. A one-question difference on this selected subset is inconclusive.

## Where the evidence disappeared

* [Reference coverage](ceiling.csv) · Of 200 questions, 195 had mapped sources and 150 of those had two parseable reference dates. For 103, both matching dated mentions were actually available. Luna supplied some relation for each matching side on 52. Only three had checked hints for both. The passages remained selectable throughout.
* [Classification](controls.csv) · On 26 old controls the guard reduced false occurrence labels with an action from one to zero. It recovered eight of 13 actual occurrences and lost three that the previous importer recognized. On 20 extra date mentions it reduced five false occurrence labels to one. It still incorrectly dated a decision to the intended deployment day. On the 20 inspected BEAM mentions, raw status agreement was 13 and checked agreement was five.
* [Event identity](projection.csv) · The guard retained 416 relations across 2,533 indexed BEAM dates. Each had a different source-local event anchor. No BEAM event acquired both a completion and deadline. This method cannot connect mentions in different turns. The empty intersection cannot establish how often those relationships coexist in BEAM.

**Next experiment** · Give the extractor one complete assertion group with numbered dates. Ask it to identify the activities first and assign each date to a specific activity and role in a single pass. Test whether this reduces reuse of one supporting verb across unrelated dates. Retain alternatives for retrieval and reserve strict checks for answers asserting an occurrence.

[Methods, sources and replay](methods.md) · [Predictions before the run](protocol.md) · [Examples](examples.csv) · [Per-question outcomes](pairs.csv)
