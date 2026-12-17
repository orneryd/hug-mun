# AI-generated study · Can Qwen answer from a short event timeline?

Codex · 17 December 2026 · Local mock, eight previously seen conversations · Independent review pending

**The timeline found more of the right messages, but Qwen answered fewer questions correctly.** Keep source evidence available. The next ingestion test should preserve who changed what, the previous and new values, units, effective time and an exact source pointer.

## What happened

| Same 32 questions | Hybrid excerpts | 96 compact events |
|---|---:|---:|
| Gemma points on 16 ordering questions | 2.5 | 2 |
| Gemma points on 16 updates | 13 | 6.5 |
| Combined credit out of 32 | 15.5 | 8.5 |
| Full-credit answers | 12 | 5 |
| Average Qwen input tokens | 4,117 | 2,495 |

[Paired cases](mock.csv) · [Method and sources](methods.md) · [Question experiments on the release head](../ledger-query/README.md)

Gemma preferred the compact answer once, tied 21 times and preferred the excerpt answer ten times. Neither method earned full credit on any of the 16 ordering questions. No truncated or invalid responses. This local judge grades whole answers. It does not run the official BEAM scorer. No paid calls. The result cannot establish that all readers would agree or that a larger classifier would fix ingestion.

## Did we find the right messages?

| Evidence per question | Cited ordering groups reached out of 2,590 | Every group reached out of 191 questions | Update source reached out of 180 |
|---|---:|---:|---:|
| Hybrid excerpts | 432 | 4 | 170 |
| 24 compact events | 313 | 3 | 164 |
| 96 compact events | 766 | 11 | 175 |

[Full audit](coverage.csv) · [Input and result hashes](datasets.csv) · [Paired estimates](summary.json)

The primary 24-row condition lost 119 groups. Increasing capacity to 96 gained 334 over hybrid, or 12.9 percentage points. The paired 95% interval was +10.48 to +15.54 points. This was an exploratory comparison. One cited turn per group is enough. An unrelated clause from that turn also counts. Of 200 ordering questions, eight had ambiguous IDs and one had missing sources. Of 200 updates, ten lacked labels, nine shared old and new IDs and one was ambiguous. All remain in the audit. Aggregates above exclude those cases. Intervals use 10,000 bootstrap draws over conversations within split, seed 20261217. No adjustment for multiple comparisons.

[Follow-up](numbers.csv) found 164 valid update questions with reference numbers present in the cited new text and absent from the question. All such numbers survived in 143 compact results, 137 short windows and 162 unrestricted selected source turns. The window recovered nine cases and lost 15 relative to the fields. No windows needed trimming. Finding a number says nothing about whether it was the old price, the new price or a date.

## What the database can already do

For a trusted change the [schema](../../../scripts/ledger-first/schema.cypher) enforces unique event IDs, required state and start, and non-overlapping periods per scope, subject and field. The [43 checks](structured.json) include a bike under repair twice, an unrelated case priority and a correction to an earlier report. This [single read](../../../scripts/ledger-first/at.cypher) returns the state and its source at an effective time.

```cypher
MATCH (v:Version {scope:$scope,subject:$subject,field:$field})
WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN v.value, v.src
```

Use [recorded time](../../../scripts/ledger-first/recorded.cypher) to ask what was known before a correction. [History](../../../scripts/ledger-first/history.cypher) and [duration](../../../scripts/ledger-first/duration.cypher) also need no reader model. These checks use synthetic trusted changes. The 806,668 grammatical mentions from 163,559 BEAM user messages remain unverified. A mention of a planned repair cannot establish a completed repair.

[Rebuilds](rebuilds.csv) changed six of 2,000 capped 96-row results. The [outer sort](../../../scripts/ledger-first/stable.cypher) differed from the original in five 96-row reads and zero 24-row reads. The three identical-document [controls](ties.json) were consistent with that outer sort. Only one uncapped BEAM replay was performed. No speed or universal determinism claim.
