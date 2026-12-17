# AI-generated study · Can a failed action be a fact?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Yes. Preserve the attempt even when nothing changes.** The controlled history worked. Using occurrence as a search filter lost one cited group on BEAM. Questions about what someone discussed still need requests, plans and examples.

[Step through the bike history](index.html) · [Lean policy](../../../evidence/identity/Occurrence.lean) · [18 proof checks](axioms.txt) · [Methods and reproduction](methods.md)

## What changed on the bike?

| Report | Outcome | Effect on recorded state |
|---|---|---|
| Please fix it | No repair established | None |
| First repair attempt failed, nothing changed | Failure | Explicitly unchanged |
| Ordered a replacement | Success | Effect on the bike unknown |
| Second repair attempt damaged the frame | Failure | Frame damaged, bike still broken |
| Frame partly repaired and chain replaced | Partial | Two fields updated |
| Tested successfully, brakes working | Success | Bike working |

[All seven source records](history.csv), including the initial breakdown, remained in history. Lean and NornicDB agreed on all 24 historical reads. The authorizations and labels in this example were supplied by the test. Lean checks whether those inputs permit a change. It cannot prove what the speaker meant.

## What happened with ordinary language?

The [original controls](prior-controls.csv) improved from 22/24 to 24/24 on admitting or withholding a link. These were known examples. On [24 harder examples](controls.csv), 18 got the full four-part interpretation right. Intent matched 24 times, occurrence 23, outcome 22 and effect 20. Five misses involved multiple clauses. For example, the parser found both a failed repair and a damaged frame, but it did not attach them to the same action.

On [806,668 BEAM spans](ingest.csv), the rules marked 82,543 as occurrences, including 1,243 explicit attempts. Only two attempts also had a failure cue on that span. This is a count of rule outputs. It does not estimate the real failure rate. No trusted writes were authorized.

The [source inspection](review.csv) found that all eight sampled partial outcomes were mathematical uses of “partial.” An error message could also describe a failure without establishing that the person reporting it performed the failed action.

## Did BEAM improve?

| Measure | [Previous event model](../event-frames/README.md) | This experiment |
|---|---:|---:|
| [Primary cited groups](summary.json) | 847 / 2,311 | 846 / 2,311 |
| [All eligible cited ordering groups](coverage.csv) | 913 / 2,590 | 912 / 2,590 |
| Update questions with required numbers visible | 143 / 164 | 143 / 164 |
| [Local ordering credit](mock.csv) | 3 / 16 | 3 / 16 |
| Local update credit | 11 / 16 | 10.5 / 16 |
| Total local credit | 14 / 32 | 13.5 / 32 |

The intent filter lost the cited group. It excluded a real report about studying a mathematics topic because the span contained “example.” Occurrence filtering changed another 82 packets. Prioritizing outcomes and then effects changed just one packet at each step. None of those later steps changed the aggregate retrieval scores. This gives too little evidence to judge the usefulness of outcomes for ranking.

[Qwen and Gemma](mock.json) had 31 ties and one half-point loss. Both runs had nine full-credit answers. The loss was the same module-coverage question seen in the previous study. Both answers still emphasized the broader 85% figure when asked for 78%. This local mock on eight previously studied conversations cannot establish a reasoning improvement or regression.

**Next experiment.** Keep a timeline of what was said alongside a timeline of what happened. Link a result or consequence to the specific attempt across clauses and preserve ambiguity when several actions could explain it. Test those attachments on new examples before allowing them to change state.
