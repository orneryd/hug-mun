# AI-generated study · Can a question find a history through an entity?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Yes, but most of the extra evidence came from earlier mentions.** Hybrid entity lookup reached 96 dated histories across 400 questions. Only five questions reached a second dated item. Following those older days gave no additional citation hits beyond the latest day.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Previous study](../date-roles/README.md) · [Lean checks](axioms.txt)

## Where the gain came from

| Added route | Cited ordering groups out of 2,590 | Updates with all required numbers out of 164 |
|---|---:|---:|
| Earlier direct-clause baseline | 947 | 144 |
| Hybrid → latest dated event per field | 950 | 144 |
| Hybrid → up to four dated events per field | 950 | 144 |
| Hybrid → most recent occurrence mention | 995 | 146 |
| Hybrid → up to four occurrence mentions | **1,016** | **146** |
| Hybrid → both histories | 1,016 | 146 |
| Keyword only → up to four mentions | 972 | 145 |
| Vector only → up to four mentions | 1,026 | 146 |

These are [retrieval diagnostics](coverage.csv). No model answered the questions or judged the results. A retrieved quote from a cited turn may still omit the relevant fact. A mention tells us when someone talked about something. It does not establish when it happened.

- **Event days.** The three extra groups came from entity lookup. Older PRECEDES steps changed three evidence packets relative to the latest day alone, without improving coverage. The [paired interval](intervals.json) for the whole dated route versus baseline was 0.00 to 0.26 percentage points.
- **Report order.** The latest mention accounted for 48 extra groups. Following earlier mentions added another 21. The full gain was 2.66 percentage points, with a paired 95% interval of 1.85 to 3.55. Among eligible ordering questions 49 improved and five worsened. The 368-question primary subset moved from 879 to 949 groups out of 2,311 and 134 to 135 updates out of 151.
- **Search method.** Vector-only entity lookup led by ten groups. The interval for hybrid minus vector was −0.86 to +0.08 points. This run does not establish a winner.
- **Context cost.** All variants used the same ceiling. Hybrid mention traversal used about 1,574 more characters per question on average and one extra entity lookup. It gained 76 groups and displaced seven. The net gain in the longest conversations was only two. See [occupancy by conversation length](budget.csv).

The [32 token-capped checks](capped.csv) moved from 65 to 66 groups with hybrid mentions and to 68 with vector mentions. The dated route stayed at 65. All retained ten numeric hits. This small check overlaps the full comparison.

## Why identity still matters

The [path review](review.csv) found a plausible sequence of ordering and installing an ergonomic chair. It also found a workshop joined to a contest through generic language about feeling stressed. A separate track had two different start dates for the same study topic. Both could describe a restart or an unresolved correction. A structurally valid link can join unrelated events.

**Next test.** Compare the entity route against filling the same number of characters with additional direct search hits. Then require an object or activity witness before joining generic phrases. Keep the dated and report-order paths separate and check whether the seven displaced groups return. The current study cannot separate the value of a better path from the value of reading more evidence.
