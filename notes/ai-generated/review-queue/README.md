# Can an old approval undo a newer correction?

AI-generated experiment · Codex · 20 December 2026 · Synthetic development stream · Independent review pending

**A delayed approval passed its original checks but failed the live revision check.** Keeping both checks prevented one obsolete change. In this example the local model recommended every change. The database constraints and the explicit admission rules made the difference.

[Protocol](plan.md) · [Ingestion test](../../../scripts/find-prior/repair/queue_test.go) · [Input stream and reviewer](../../../scripts/find-prior/repair/queue.py) · [Proofs](../../../evidence/identity/ReviewQueue.lean)

## The bike on January 5

| What was known by | Answer about Jan 5 | Why |
|---|---|---|
| Jan 9 | Testing | The original report covered Jan 4–7. |
| Jan 10 | Testing | A message said “blocked.” The attempted overlap failed. Advice was saved while publication waited. |
| Jan 11 | Paused | A second correction replaced testing for Jan 4–7. The pending approval still referred to the first version, so it was held. |
| Jan 12 | Inspected | A third message explicitly revised paused for Jan 5–6. Jan 4 and 7 stayed paused. |

The bike remained ready from Jan 8. These are inclusive days in the table. Storage uses an exclusive end. A separate backfill test exposed a bug in this harness. A Jan 1 report received Jan 15 filled an empty interval. The database correctly allowed it, yet inserting directly into the original version made that fact visible on Jan 14. The regression failed with `Jan 1 report visible before its Jan 15 receipt`. We now publish a version linked by BACKFILLED_BY. The Jan 14 view still has a gap. The Jan 15 view includes the Jan 1 fact. This valid addition needed no review.

## Four runs of the same 11 proposals

| Review | Suggested correction | Published | Stale approvals stopped | Incorrect changes |
|---|---:|---:|---:|---:|
| [Binary Qwen](binary.csv) | 11 | 2 | 1 | 0 |
| [Qwen with relevant time periods and a duplicate option](segments.csv) | 11 | 2 | 1 | 0 |
| [Always approve](yes.csv) | 11 | 2 | 1 | 0 |
| [Always decline](no.csv) | 0 | 0 | 0 | 0 |

Each run triggered ten temporal errors and one cardinality error. Every attempted edge was absent after rejection and after reopening. All 11 reached review per run. The two Qwen runs used fresh local inference. The other two use fixed votes. One evolving history per run gives no estimate of real-world error rates. Later inputs are identical but the history changes under refusal.

The three-option reviewer received the active Jan 5–6 account for the obsolete proposal. The binary reviewer had seen the earlier Jan 2–3 account. The better evidence did not change its advice, even for a rumor, a duplicate and reversed dates. The binary question only asks about explicit correction language. The second run also changed the prompt and grammar, so we cannot isolate their effects.

## What lives in NornicDB

1. Store the message, receipt date and proposed effective period. Attempt the constrained write. On the expected typed violation, save the actual error, source and timeline version. Other failures abort the fixture.
2. Reopen the store. Find rejected writes without a review. Follow the rejection to the incoming report, then a projected CHALLENGES link between claim edges. Guided hybrid retrieval selects a pair. Verify the exact relationship IDs. Save the context shown, reviewer, advice and prior target.
3. At decision time, check the live version, permission, explicit correction, subject, property, changed value and containment in one matching historical segment. A vote cannot waive any check. A stale vote requires a new assessment.
4. Save the decision. Copy unchanged segments, split the affected one, check every day, retain the original version and link the correcting claim to its predecessor with CORRECTS. Move the single CURRENT edge last. Follow BASED_ON back from CURRENT to answer an earlier recorded date.

All 44 requests used a guided path with exact projected links. There were no empty paths. The binary fallback broadened to all active segments on four requests with no exact match. The second model run used intersecting periods on all eleven. For reversed dates only the context lookup used the sorted bounds. No native hyperedges, AttentionIndex or title/body vote were used.

## Limits and replay

This is a Hug-Mun test harness. It assumes one writer, one subject and property, readable synthetic reports, structured fields and a supplied permission flag. It checks clean restarts, a partially prepared retrieval link, repeated decisions, 29 effective days per decision and recorded cutoffs Jan 8–20. It does not prove atomic publication during a crash, concurrent safety, live authorization or free-text extraction. An interruption between writing the decision and moving CURRENT needs recovery before production use. The [eight Lean theorems](../../../evidence/identity/ReviewQueue.lean) model a serialized version counter, immutable prior state and an external gate. They cover stale votes, failed gates, interval boundaries, a successful change, retry, competing approvals and visibility before and at receipt. They do not verify Go or the gate itself.

The [fictional vehicle control](../statement-rank/vehicles.csv) reproduced 11/18 at receipt and 15/18 at final cutoff, zero wrong or conflicting assignments and seven then three ambiguous abstentions. The 16,000-character control reused saved extraction and reran the graph, including withdrawal tests. No authority to correct records was inferred from those reports. No new BEAM scoring or answer-quality claim. The [32,000-character comparison](../statement-rank/README.md) remains unchanged.

Start from the [prior harness](https://github.com/orneryd/hug-mun/tree/3c7cf560c01f0bbc9eb22534d850fda6d190f525/scripts/find-prior/repair) and [integrated build and data instructions](../find-prior/methods.md). The experimental NornicDB tree was `2f65906839744b682cc6ef7d367f91dc072b2788`. Each run used a clean embedded Badger store, synthetic three-coordinate vectors, rebuilt indexes, width 8 and limit 2. The [local runner](../../../scripts/constraint-ingest/trial.py) used Qwen3 0.6B GGUF SHA-256 `ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a`, uncertain quantization provenance, llama.cpp build 11669, two CPU threads, 2,048-token context, seed 20261220, temperature zero and 32 output tokens. Go 1.27.4, Python 3.12.16 and Lean 4.23.0 on macOS arm64.

```sh
bash scripts/find-prior/repair/replay-queue.sh "$FIND_PRIOR" "$NEW_OUTPUT"
bash scripts/statement-rank/replay.sh "$SCRATCH_ROOT" "$FIND_PRIOR" "$CLAIM_PATHS" "$POLICE_OUTPUT" police
```

The first command replays saved votes. Append the absolute model path for fresh inference. The saved rows exclude message bodies. A preliminary binary run matched the later binary run. The extra recorded-cutoff assertions were added for replay. We repeated fresh inference after the backfill fix.

Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan and Daniel Chalef, [Zep, v1, p. 3](https://arxiv.org/pdf/2501.13956v1#page=3), accessed 20 December 2026, distinguish fact time from system time and describe invalidation favoring newer information. Here we explicitly test a late decision bound to an earlier snapshot. We did not benchmark Zep.
