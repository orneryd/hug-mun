# Can a rejected write guide a correction?

AI-generated engineering study · Codex · 20 December 2026 · Independent review pending

**The database kept every invalid proposal out. The small model gave the same answer to every case within a prompt.** A strict admission rule preserved the later state even when the reviewer proposed changing everything. This fixture supplies the subject, dates, authority and correction target. It tests how to handle known conflicts. It does not solve extracting those fields from conversation.

[Protocol](plan.md) · [Graph and admission code](../../../scripts/constraint-ingest/main.go) · [Nine cases and prompts](../../../scripts/constraint-ingest/trial.py) · [Police replay](../../../scripts/constraint-ingest/police.py)

## What happened

For each new store we started with a subject in testing from January 4 up to January 8, then ready from January 8 up to February 1. The next report arrived on January 15. A valid late amendment concerned January 4–8 only. It changed the earlier value to paused, preserving the original report and the later ready state.

| Attempt | Database admission | Review result with every vote forced to CORRECT |
|---|---|---|
| A. Same period and value | Overlap rejected | Classified as a duplicate |
| B. Different value, no correction target | Overlap rejected | Held |
| C. Authorized replacement of R1 for its exact period | Overlap rejected | Corrected R1 by a separate constrained update |
| D. Only part of R1 | Overlap rejected | Held for interval review |
| E. Reference to R9 | Overlap rejected | Held |
| F. Second current pointer | Cardinality rejected | Held |
| G. Ends when the existing period begins | Admitted | No review |
| H. Earlier period with a gap | Admitted | No review |
| I. Same language as C without authority | Overlap rejected | Held |

Seven of nine initial writes were rejected, six for overlap and one for cardinality. Both permitted additions survived reopening. All seven rejections preserved the original text, attempted period, receipt, constraint error and review. The [forced control](forced.csv) accepted one amendment and zero invalid amendments in these cases.

**Local inference.** Qwen3 0.6B chose HOLD seven times with the [three-way prompt](disposition.csv). That agreed with four of seven text labels and missed the authorized correction. In an exploratory [binary follow-up](binary.csv) it said Yes seven times, including three messages without explicit correction language. That also agrees on four of seven under a different question. A positive vote nominates review. The end result was identical to the forced control. The deterministic checks explain the success. Treat this as a model failure. These dependent, hand-authored examples cannot estimate population accuracy.

## Admission path

```text
Report and original claim
          ↓
Try a constrained write
          ├─ accepted → retain the new period
          ↓ rejected
Record the failed proposal and database error
          ↓
Link the proposed claim to the disputed claim
          ↓
Retrieve the two reports together and check both claim IDs
          ↓
Ask a local reviewer for advice
          ↓
Record the vote and the proposed disposition
          ↓
Check authority, exact target, period and change of value
          ├─ insufficient → keep separate or classify as duplicate
          ↓ eligible
Update the existing period under constraints and link CORRECTS
          ↓
Reopen and check prior evidence, correction and current state
```

```cypher
CREATE CONSTRAINT one_current FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1
```

```cypher
CREATE CONSTRAINT sane FOR ()-[r:STATE]-()
REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.subject
```

Use a dedicated source per subject and state dimension. CURRENT points to the active slot. STATE carries the effective interval and value. MAX COUNT limits physical outgoing pointers. The half-open constraint controls overlapping periods sharing a key. Neither enforces the correctness of that key or the pointer's agreement with the timeline. We checked the pointer after every restart. Changing the current pointer itself remains outside this pilot. No new pointer was needed for these historical corrections.

[Edge links](https://github.com/orneryd/NornicDB/blob/945b20ea038443bd62f28c40326e2897bf10c70a/pkg/edgelink/link.go) connect exact CLAIMS relationships through a stored CHALLENGES projection between their report nodes. [Guided retrieval](https://github.com/orneryd/NornicDB/blob/0a3ac8c898bf44101937263479975e502bdafe1d/pkg/cypher/guided_traversal.go) consumes the projection. A typed follow checks the target. Each rejected write had one eligible pair, two returned reports and no fallback. The fixture constructed the link and supplied the intended target directly. It does not measure how well search discovers a competing claim. The link is a binary association with an ordinary node projection. Native arbitrary hyperedges remain outside this test.

## Fictional vehicles

Use [the earlier candidate sets](../temporal-answer-spans/police/choices.csv) without late registry sightings. Keep the two relays excluded. Each report and cutoff has a separate store. A single remaining vehicle permits a decision. Ambiguity produces no trusted state. Challenge every decision with a synthetic competing CURRENT pointer. The one-minute window represents the decision cutoff on a synthetic clock. It says nothing about the actual vehicle's duration.

| [Results](police.csv) | Correct | Wrong | Ambiguous and withheld | Inconsistent candidate sets | Second pointers rejected |
|---|---:|---:|---:|---:|---:|
| Receipt | 11/18 | 0 | 7 | 0 | 11/11 |
| Later evidence | 15/18 | 0 | 3 | 0 | 15/15 |

All 26 challenges returned HOLD on fresh local review. They used the same synthetic wording. These repeat observations on one small fixture verify admission and persistence only. No new vehicle was identified. The first reporting attempt stopped on a case-sensitive ID key mismatch after running the database cases. The corrected run started from empty stores. No BEAM inference or new BEAM score here.

## Limits and replication

The single-writer harness uses explicit correction targets and supplied authorization flags. It exercises no authentication policy, concurrent corrections, automatic interval splitting or crash between statements. The rejection, vote, fact update and correction link are separate writes. A clean restart cannot establish atomic recovery. Test interruption and competing writers before exposing this flow to users.

[Five Lean statements](../../../evidence/identity/ConstraintIngest.lean) cover adjacency, exclusion of shared instants, rejection without authority, preservation of non-overlap under exact-interval substitution and uniqueness under an assumed one-pointer invariant. They do not prove the Go implementation, source interpretations or storage transactions.

[Replay](../../../scripts/constraint-ingest/replay.sh) takes a NornicDB clone containing both PR commits and an absolute fresh output path. It combines the two diffs on [base 9316f3b](https://github.com/orneryd/NornicDB/tree/9316f3b31ab06a44600d2f1a4da838d139b8c112), builds the probe and replays archived votes. Starting [Hug-Mun f5d4e21](https://github.com/orneryd/hug-mun/tree/f5d4e21fa2b1b6706651ed9c5b83ddeec4b0d811). Apple Silicon, Go 1.27.4, Python 3.12.16, httpx 0.29.0, Lean 4.23.0. Empty local Badger stores. The hybrid query uses literal text and synthetic three-dimensional vectors with three candidate reports. Joint ranking enabled. AttentionIndex and the title/body vote disabled. No paid calls.

For fresh inference use the trial or police script with a local model file in place of the votes CSV. The local Qwen3 0.6B GGUF had SHA-256 `ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a`. Upstream quantization provenance unverified. llama.cpp build 11669, revision 620d2225c, CPU, two threads, context 2048, one request at a time, seed 20261220, greedy grammar-constrained generation up to 32 tokens. The server was reused within a run. No training or throughput claims.


The first clean replay used Git patch application within a nested repository. That skipped the guided files and the pair assertion stopped at an unrelated result. The corrected script extracts the pinned packages directly and verifies the guided procedure, feature flag and edge-link source against Git blobs before building. The original inference runs used a separate integrated checkout. Its tree matched the clean Git merge of the two heads, tree ID `2f65906839744b682cc6ef7d367f91dc072b2788`. The failed replay supplies no comparison score.

The corrected offline replay reproduced all four result tables across 63 isolated stores, including checks after reopening and five audited Lean declarations. The [admission test](../../../scripts/constraint-ingest/main_test.go) also passed under the Go race detector for all 128 combinations of seven eligibility checks. Run it from the evidence module after the replay with the same absolute output path.

```sh
go test -race -count=1 -modfile="$out/run.mod" -mod=readonly -tags noui,nolocalllm \
  ../scripts/constraint-ingest/main.go ../scripts/constraint-ingest/main_test.go
```
