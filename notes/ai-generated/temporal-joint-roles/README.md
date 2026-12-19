# AI-generated study · Which activity does each date describe?

Codex · 18 December 2026 · Previously examined BEAM panel and fictional reports · Independent review pending

**Joint assignment helped Luna distinguish a completion from a deadline. It added three correct evidence pairs on BEAM, with substantial uncertainty.** The fictional reports exposed a tradeoff. Asking for more information in one pass damaged partial identifiers even when all times were correct.

## The example

[Testing case 11](../temporal-attachments/controls.json) mentions finishing on February 1, 2026, ahead of a February 8 deadline. The earlier one-date method called both dates completions. In the new joint pass Luna labeled both roles correctly. The numbered version cited “on” as evidence for completion and omitted the deadline action, so the rules withheld both. The [literal-word version](literal/examples.csv) supplied acceptable evidence for each and [NornicDB returned both](literal/coexist.csv) without a special repair.

```text
Testing
  ├── completed    February 1, 2026   “finished”
  └── due by       February 8         “deadline”   year unstated
```

## BEAM

The [comparison](numbered/paired.csv) requires a matching source and calendar day for both endpoints. All 200 questions stayed in the run. Of 195 with usable source mappings, 150 had two readable reference dates and 103 offered distinct candidates matching both. All methods kept the same 2,628 candidate appearances and 16,000-character limit.

| Luna extraction | Repeated cue groups | Both endpoints with raw hints | Both endpoints with checked hints |
|---|---:|---:|---:|
| One date at a time | 33 | 55/195 | 55/195 |
| Joint, numbered words | 14 | 55/195 | 58/195 |
| Joint, literal words | 17 | 55/195 | 58/195 |

Each checked joint method gained five pairs and lost two against the earlier checked run. The numbered change was +1.54 percentage points with a paired 95% interval of −1.03 to +4.12. The earlier [plain passage run](../temporal-hints/README.md) also reached 58. This is encouraging evidence for studying assignment, with no established improvement over plain retrieval.

The [same 12 duration cases](numbered/calendar.csv) were comparable across all methods. Each checked method matched **8/12 original and 10/12 corrected-v1**. Plain passages matched 7/12 and 9/12. The corrections change two labels on this subset. We measured retrieval and calendar arithmetic. No final answers or judge scores were regenerated.

[Diagnostic](numbered/diagnostic.csv) · Both relevant mentions carried checked hints on only four questions with numbered words and one with literal words. The reader could still select bare passages. Neither run produced a BEAM event with both a completion and a deadline under the source-local identity rule. On the [20 inspected BEAM dates](literal/controls.csv), literal role agreement fell from 16 to five after the evidence checks. The rules can discard a useful interpretation when its pointers are incomplete.

## Fictional police reports

Each trial includes 20 reports with two relays excluded from vehicle matching. Correct matches below require exactly one candidate and agreement with the authored key. The final column uses additional reference sightings.

| Method | Time field correct | Correct single match at receipt | Correct single match later | Wrong single matches later |
|---|---:|---:|---:|---:|
| Earlier specialist | 20/20 | 10/18 | 14/18 | 0 |
| Joint numbered, raw | 17/20 | 6/18 | 10/18 | 1 |
| Joint numbered, checked | 9/20 | 3/18 | 7/18 | 0 |
| Joint literal, raw and checked | 20/20 | 8/18 | 12/18 | 0 |

[Numbered results](numbered/dispatch-links.csv) · [Literal results](literal/dispatch-links.csv) · [Clock evidence](literal/clock.csv)

Literal extraction recovered all 19 stated observation times, including relative minutes, and preserved one unknown. It still had one wrong unique match at receipt. Later evidence left three ambiguous reports, two conflicts and one unknown. The [timeline](literal/checked-timeline.csv) shows the two lost matches against the earlier run. Report r08 lost the suffix 42. Report r09 placed the 2 beside the 8 instead of in position two. Neither error involved time arithmetic. A correct time alone cannot identify a vehicle.

**Next test** · Preserve the original text. Compare joint date and activity extraction with a separate pass for identifier positions and provenance. Combine them only through the original report ID. Test both panels and measure lost correct matches before considering any database changes.

[Methods and replay](methods.md) · [Initial protocol](protocol.md) · [Exploratory follow-up](literal-plan.md) · [Lean rules](../../../evidence/identity/JointTime.lean)
