# AI-generated study · Can a remembered event supply a missing date?

Codex · 17 December 2026 · Exploratory · Independent review pending

**The bike example worked. The same rule found no supported dates on BEAM.** Guessing a date from a related topic changed 160 packets without improving either aggregate score. The useful change was searching individual conversation turns even when they lacked a resolved event or entity.

[Protocol](protocol.md) · [Methods, sources and reproduction](methods.md) · [Previous explicit dates](../semantics/temporal.md)

## When the question supplies no calendar date

On 379 questions, 172 ordering questions and 163 updates were eligible. The same maximum of 16,000 characters applied to each. “Complete” means that required numbers appeared in the evidence, without judging an answer.

| Search policy | Ordering groups / 2,257 | Complete updates / 163 | Total characters |
|---|---:|---:|---:|
| Previous direct and entity search | 967 | 146 | 5,078,933 |
| Also search turns by BGE-M3 similarity | 1,038 | 157 | 5,399,301 |
| Also resolve a named event | 1,038 | 157 | 5,399,301 |
| Instead guess a date from a related topic | 1,038 | 157 | 5,407,342 |
| Favor nearby turns in report order | 1,034 | 157 | 5,417,870 |
| Favor all dated turns | 1,037 | 157 | 5,439,131 |

[Individual results](packets.csv) · [Paired comparisons](intervals.json)

- **Named events.** The [resolver](trace.csv) found no usable cue on 355 prompts and only generic terms on five. Of the [remaining 19](unsupported.csv), five had no turn containing all required words, ten had matches without a single clear date, and four had dated matches rejected by the rule. All 379 reverted to turn search. This measures zero coverage for this rule. It cannot tell us whether a correctly resolved event would help.
- **Topic guesses.** A plausible date was available for 180 prompts. Six ordering questions improved and six regressed. The net change was 0.00 percentage points (paired 95% interval −0.37 to +0.37). On the primary subset, 990/2,149 groups versus 991/2,149, with updates tied at 146/151.
- **Hidden dates.** In a [separate check](masked.csv), matching words after hiding the dates landed in the original range on 9/21 prompts, versus 3.22 expected from a uniformly chosen dated report. All hits were on range questions. Knowing a broad period does not identify a specific event.
- **Controlled bike story.** With [hand-set topic scores](../../../scripts/ledger-first/test_implicit_anchor.py), the move on March 14 located the March 13 breakdown and March 15 return despite reversed reporting order. Competing move dates caused abstention. A higher score for a different bike could still win, and a figurative use of “moved” was accepted. Keep inferred dates provisional.

## Did the extra space explain the gains?

The [follow-up](caps.json) capped each undated question at the actual number of characters used by the previous policy. Dense search consumed 5,059,816 in total. It retained **all 11 update gains** with zero losses (+6.75 percentage points, 95% interval +3.57 to +10.43). The ordering gain fell to 30 groups, with 38 questions improving and 36 regressing (+1.33 points, −0.22 to +3.00). A deterministic shuffle yielded 938 groups and 144 updates. Adding inferred topic dates to dense search reached 995 groups versus 997 without them, with updates tied.

Across the full 400, carrying forward the earlier 21 explicit-date packets unchanged, the prior totals were 1,043/2,590 ordering groups and 147/164 complete updates. Dense turn search on the undated prompts reached 1,114 and 158 under the fixed ceiling, or 1,073 and 158 under the tighter caps. No new model answers or official BEAM grades were produced.

## Where to look next

[All six remaining misses](numbers.csv) had the required numbers elsewhere in already selected user turns. Removing the final packing limit recovered none. Adding every clause from the extra suggested turns recovered four, and inspecting entire selected turns recovered six. Those checks exceed the budget.

Test whether selecting the clause containing the relevant measurement alongside its qualifiers recovers those values at the same cost. For event references, test linking a date in a separate turn with a clear reference to the event. Require abstention when competing dates remain. These are Hug-Mun experiments. No database change follows from this result.
