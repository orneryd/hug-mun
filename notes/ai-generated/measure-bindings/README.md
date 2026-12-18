# AI-generated study · What does each number measure?

Codex · 17 December 2026 · Exploratory · Independent review pending

**The importer recovered a shard count that it had confused with throughput. The new ranking tied simple digit search on the primary test.** A separate live NornicDB replay confirmed that snapshot reads can trigger promotion and affect which excerpts reach a reader. The extra reads did not improve either coverage measure.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Frozen results](summary.csv) · [Live results](access/summary.csv) · [Proof inventory](axioms.txt) · [Reproduce the study](methods.md#reproduction)

## What changed

Previously the importer could pair a number with a property simply because both appeared in a clause. The new rule looks for a direct attachment and checks the unit. A service running on three shards to improve throughput has a shard count of three. The sentence gives no throughput rate. A report of 180 ms latency can instead support a latency of 0.18 seconds. Uncertain evidence remains searchable.

[Ingestion](stores.csv) checked 562,458 number spans and admitted 6,301 local measurement candidates. Each candidate still needs interpretation. In the [12 previously inspected examples](review.csv), three retained measurements were supported, including the corrected shard count. Nine were withheld, including two plausible measurements lost to strict matching. In 20 additional clauses, nine looked supported, six contained errors and five were unclear. The errors included per-second rates mistaken for totals, a version suffix and a status code mistaken for counts, and proposed values treated as observations. This was a small machine review.

## BEAM coverage

| Retrieval | Complete updates at exact A cap / 164 | Complete updates at 16,000 characters / 164 | Ordering groups at 16,000 / 2,590 |
|---|---:|---:|---:|
| A · Hybrid baseline | 158 | 158 | 1,114 |
| D · Digits and words | 160 | 159 | 1,114 |
| R · Earlier participant matching | 159 | 159 | 1,114 |
| H · Earlier graph plus participants | 159 | 160 | 1,117 |
| U · Direct measurement and units | 160 | 160 | 1,114 |
| T · Also check report and valid time | 160 | 160 | 1,114 |
| X · T after earlier graph expansion | 160 | 160 | 1,117 |
| L · T plus live report traversal | 160 | 160 | 1,114 |
| W · Also use promotion | 160 | 160 | 1,114 |
| Z · Keep earlier graph expansion with W | 160 | 160 | 1,117 |

The primary comparison was T against D at A's actual packet length. Both recovered 148/151 eligible updates on the primary subset, with zero wins or losses. At 16,000 characters T gained one update across all questions, with a paired 95% interval of 0.00 to 1.88 percentage points. At the exact A cap every policy recovered 1,114 ordering groups. The earlier G expansion needs spare room. The [full comparisons](intervals.json) and [live comparisons](access/intervals.json) are exploratory on the same 400 prompts. These measurements track cited turns and literal visibility. No model answered or graded this run.

## What ran together

1. Start from cached hybrid retrieval. Build [5,985 live nodes and 4,873 report links](access.csv) in 100 isolated databases. The temporal constraint applies to report slots. Use NEXT_REPORT across gaps on ordinary nodes. A common metric and unit permit discovery across subjects, without resolving identity.
2. Run one snapshot traversal per question with db.temporal.asOf. Materialize nodes with ON ACCESS enabled. The [separate integration check](live.csv) confirmed that scalar reads left access counts unchanged, three historical node reads activated the review tier and three current reads raised the count to six. All 71 sampled pairs passed overlap, gap, snapshot and preservation checks.
3. Feed linked and promoted positions into ranking. Traversal exposed 251 additional clause positions across 107 questions. Nine additional positions were promoted across eight questions. At 16,000 characters traversal changed 50 packets compared with T. Promotion changed three more compared with L. Neither comparison gained a group or complete update. Z retained the same scores as X.

There are two distinct time limitations. A graph snapshot records what was stored at a point in database history. An effective date records when a measurement applied. Only 15 candidates had parsed date bounds across ten conversations, and some dates described surrounding events. The one question with a single usable day was in a different conversation. **No question positively tested a matching dated measurement.** The temporal benefit is therefore unresolved.

## Next experiment

Use new conversations containing two entities with the same metric, changes of unit, explicit start and end dates, corrections, repeated reads and gaps. Hold out the expected timeline. Ask about dates before, during and after each observation, including dates where the answer should be unknown. Score the entity, value, unit, time and supporting quote together. Require a rate to retain its denominator. Keep version strings, status codes and plans separate from observed measurements.
