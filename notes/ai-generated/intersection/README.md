# AI-generated study · Do repeated temporal and causal searches find better evidence?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Keep the previous retrieval baseline.** Repeated search recovered eight more ordering groups than one parallel pass but still missed 20 relative to the baseline. The two searches often picked the same clause. They never both reached it through graph edges. The test measured evidence visibility, without generating or grading answers.

[Protocol](protocol.md) · [Design](design.md) · [Methods and sources](methods.md) · [Results](summary.csv) · [Paired intervals](intervals.json)

## What the loop did

Each question started with scope-filtered hybrid search. Local Qwen suggested search terms for time and explanation. Separate workers retrieved reports, followed links and selected terms for the next round. Coupled searches gave more weight to terms from reports that both workers picked. We kept the same 16,000-character limit.

| Method | Ordering groups / 2,590 | Complete updates / 164 |
|---|---:|---:|
| A · Previous hybrid, dense and explicit dates | 1,114 | 158 |
| B · Temporal expansion | 1,075 | 158 |
| C · Explanation and outcome expansion | 1,111 | 159 |
| Single parallel pass | 1,086 | 158 |
| Repeat independently | 1,090 | 158 |
| Repeat together, no intersection bonus | 1,094 | 158 |
| D · Repeat together and reward intersections | 1,094 | 158 |
| E · Also apply verification | 1,094 | 158 |

On the 368-question primary subset, D found 1,022/2,311 groups versus A's 1,043 (−0.91 percentage points, paired 95% interval −1.68 to −0.14). Updates were 147/151 versus 146. Across all 400, D improved 17 ordering questions and hurt 27. Giving every arm the previous packet's actual character count as its maximum left D at 1,093 versus 1,114. The loss persisted.

Compared with a single pass, D improved 15 ordering questions and hurt seven. The net difference of +0.31 points had an interval of −0.11 to +0.76. Shared feedback added four groups over independent iteration (−0.04 to +0.38 points). The final intersection bonus alone changed one packet and neither score. Reciprocal rank fusion already favors common reports, and reordering the same selected reports can disappear during chronological rendering.

C's extra update was 1M-21, index 11. Every expansion found it. The coupled run also lost 10M-01, index 10. Neither example had a causal or outcome hop among the coupled finalists in any round. The one-question gain cannot establish a causal reasoning benefit.

## Agreement and verification

At the [last scored round](rounds.csv), all 400 questions had some common reports. Both workers had an active signal on a shared report for 393 questions. They selected the same active clause for 329. A signal can be a word, cue or edge. Only six questions had a causal or outcome hop among their final representatives, versus 384 with time or report-history hops. No representative was reached through edges on both paths in any scored round.

**Zero verified claims** was required by the available inputs. The search paths could reuse one passage. BEAM supplied no trusted mapping here from those hits to independently attested claims. E therefore retained D's provisional evidence. This tells us the rule withheld promotion under missing provenance. It gives no estimate of factual accuracy.

[Thirteen Lean proofs](axioms.txt) check the admission conditions, including live evidence, distinct origins, direction, conflict blocking and invariance to repetition. All [20 constructed cases](fixtures.csv) produced the expected decision after both one and 100 rounds. Three passed, including cases with a retired or future dispute. The remaining 17 were withheld. Host-supplied identity, testimony and conflict completeness remain assumptions.

## Did the searches settle?

[Scored run](queries.csv) · [Extension design](extension.md) · [Unscored extension](limit.csv)

At four rounds, 179 searches were stable, five alternated between two states and 216 were unresolved. Continuing only those 216 added 160 stable results and 56 two-state cycles. **339 settled and 61 oscillated** by round ten. No additional two-sided graph hit appeared. The extension measured stability only.

**Next experiment.** Preserve A's selected evidence. Ask each branch to identify a specific missing link and return a cited supporting clause or abstain. Prioritize constructing cross-turn event identity and source lineage. Test with controlled, independently supported causes, copies and live corrections. Use a separate challenge set with adjudicated causal questions before interpreting convergence as support for a real-world explanation.
