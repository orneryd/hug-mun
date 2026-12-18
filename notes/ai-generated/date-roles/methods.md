# AI-generated methods · Date roles during ingestion

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) dcedeee · [Prior study and reproduction](../two-clocks/methods.md) 9582781 · [BEAM release, splits and rights](../beam-full/methods.md) · [Input hashes](../ledger-query/datasets.csv)

## What changed

The [prior date recognizer](../../../scripts/ledger-first/clock_dates.py) found 1,311 candidate observations with a participant key among 82,543 candidate occurrences. This comparison uses all 1,311. It cannot recover events discarded earlier. Date extraction, participant identity, report turns, candidate occurrences, retrieval index, search hits and earlier model decisions are frozen. The identity graph is an offline view that may reflect later information.

The [classifier](../../../scripts/ledger-first/role_infer.py) verifies the previous candidate files and reports against their hashes. For each target clause it selects the nearest matching date span from that report, highlights the date, and passes the clause plus up to 110 characters before and 90 after the span. Clauses longer than 300 characters are shortened to the outer 145 characters at each end. The model sees no probing question, answer, benchmark grade, metadata calendar or explicit timeline. The source text itself may contain questions, code, project dates or misleading instructions.

Qwen4 35B A3B GSQ RCO Q2_K_XL on the direct Radeon llama.cpp server, build b13145-efa8709c5, used temperature 0, seed 20261217, disabled thinking, a 16-token ceiling and constrained output. We checked filename and server build, without rehashing the weights. The six-at-a-time reference concatenates one letter per item in frozen order, including a final smaller batch. This can expose nearby or later clauses in one prompt. The individual run gives each candidate its own request with the same instruction and a single permitted response letter. No preceding exchanges are included. The server can reuse cached prefixes. No T3, Bifrost, paid service, answer generation or judge.

| Code | Intended reading of the highlighted date |
|---|---|
| O | Actual occurrence of this event |
| S | Start of this activity |
| D | Deadline, plan, goal or scheduled date |
| R | Reference, version, quoted data or another event |
| C | Explicit revision of an earlier account |
| U | Uncertain or unattached |

## What can enter the projection

The three policies are paired across batch and individual requests. The [runner](../../../scripts/ledger-first/role_graph.py) preserves every observation in the original graph. These secondary projections only control which additional temporal edges can be followed.

| Batch | Individual | Policy |
|---|---|---|
| occ | single_occ | Occurrences and independently corroborated revisions |
| typed | single_typed | Also admit starts on a separate field |
| checked | isolated | Also require proximity and compatible date cues |

All policies require a unique matching date span for the assigned day and locality. Checked requires a span in the clause or a gap of at most 64 characters without a recognized sentence or line boundary. It vetoes listed prefixes such as deadline, by, version and as of, and adjacent clock times. It requires a start cue near a proposed start and vetoes that cue for an occurrence. A unit test caught a period at the end of a clause missing from the gap. The corrected proximity flags differed on 13 BEAM items and two controls. All other features and every Qwen input were checked unchanged before scoring.

The [compiled Lean selector](../../../evidence/identity/Roles.lean) requires an explicit correction cue in addition to C. It delegates to [the earlier clock gate](../../../evidence/identity/Clocks.lean), requiring a newer, same-action version pointing to the current claim for that day and field. It does not support a change to the date itself. D, R and U cannot enter either temporal field. See the [ten theorem checks](axioms.txt). The proofs assume accurate host flags, labels and keyed histories. They cannot establish which event a date really describes. A separate [fixture](../../../scripts/ledger-first/test_roles.py) supplies labels and tests an explicit revision, two kinds of PRECEDES and 12 historical reads. The tests compare 1,344 combinations against the host route including unsupported labels.

The [probe](../../../evidence/chainprobe/timeline.go) uses independent grouped epoch constraints for effective days and report turns. It stores each scope in a fresh embedded graph on orneryd [NornicDB release/v1.5.6 at 164e2057](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5). See the [temporal guide, lines 35–53](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/docs/temporal-patterns/index.md#L35-L53), accessed 17 December 2026. The [verifier](../../../scripts/ledger-first/clock_graph.py) partitions by participant and field, compares stored edges against Lean and sorted tracks, and checks [Cypher reads](../../../evidence/chainprobe/state.cypher) at the claim turn, the preceding turn and the final track turn. Shared reads recur across policies. The probe imports records in a batch. The one-at-a-time condition applies to inference.

## Review and evaluation

The original controls motivated the [initial sensitivity check](sensitivity.md) and [rotation experiment](batching.md). The [expanded comparison](individual.md) covers every candidate. [Labeled review](review.csv) 4e7e206 contains the 48 lowest full-population digests and up to eight lowest per predicted batch class. They overlap. Codex reviewed cropped pairs without the associated predictions or benchmark labels, after observing run progress and the earlier examples. Multiple letters denote plausible readings. The same review was used on both sides. It is neither independent human validation nor BEAM ground truth. The class-stratified selection depends on the batch predictions. Use the full-population sample first. The [review script](../../../scripts/ledger-first/role_review.py) separately counts exact agreement on unambiguous items, any permitted label on all reviewed items, and admitted claims on unambiguous items. Positive counts in the sample are small.

The [synthetic rotation check](../../../scripts/ledger-first/role_batch.py) changes batch width, relative position and neighbors. The numbered condition changes the instruction, grammar and token ceiling together. Each case is reused across positions. No direct attention measurements were taken. The comparison is diagnostic only.

The [reader](../../../scripts/ledger-first/role_read.py) adds one-hop neighbors of the 96 direct matches in either direction. It preserves direct matches first, the old ranking, original quotes and report order. Each policy has report-order, day-order, revision-only and combined variants. [Evaluation](../../../scripts/ledger-first/relation_audit.py) replays the 36 old arms and compares against wide_day, with additional strict and matched-format contrasts. It keeps the same 400 questions at 16,000 characters and 32 with individual tokenizer ceilings. Prior primary split excludes conversations 1 and 2 per dataset size. Ordering counts cited groups retrieved. Updates count questions with every required numeric value visible in cited evidence. These measures do not test final answers. Paired 95% intervals resample conversations within size 10,000 times with seed 20261217. Degenerate intervals from identical observations cannot establish general equivalence.

## Reproduction

Use the [two-clock workspace](../two-clocks/methods.md#reproduction) as T and keep its previous workspace links. Use the same Python 3.12 environment, model and protected local connection settings. F contains frozen inputs, C the chain experiment, I the alias experiment, V provisional identities, A frames, O occurrences, U the dual study and B the BEAM files. N is a clone containing the pinned release object. Run in Bash from Hug-Mun with Lean 4.23.0 available. Only reuse previously reviewed data if the digests match. Prompts, model cache and raw passages remain private.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
Q=$(mktemp -d)
R=$Q/results
mkdir "$R" "$Q/build" "$Q/source"
ln -s "$T" "$Q/previous"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
for test in provisional frames occurrence dual context relations clocks roles; do
 sh "evidence/identity/check-$test.sh"
done
cp "$Q/build/roles-axioms.txt" "$R/axioms.txt"
REV=164e2057b8ca4a3f3b9f1d22ad592ac0366278e5
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/dualprobe" "$G/main.go" "$G/timeline.go")
"$P" "$D/test_roles.py" "$Q/dualprobe"
"$P" -m unittest discover -s "$D"
"$P" "$D/role_infer.py" "$Q" "$F"
"$P" "$D/role_votes.py" "$Q" "$F"
"$P" "$D/role_batch.py" "$Q" "$R"
"$P" "$D/role_graph.py" "$Q" "$R"
"$P" "$D/role_review.py" "$Q" "$R" notes/ai-generated/date-roles/review.csv
"$P" "$D/role_read.py" prepare "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O"
for mode in coverage capped; do
 "$P" "$D/role_read.py" "$mode" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$R"
done
```

The [prediction cache verifier](../../../scripts/ledger-first/role_votes.py) binds each label to the model, request hash, batch index and observation. The input hashes in the public results refer to the cropped text pairs, without model instructions. Retain the ordered input list and the private cache to replay a given model run exactly. Live inference may differ.

The final run passed 61 Python tests, the focused release probe tests at 90.8% statement coverage, and the repository's [Go module checks](../../../evidence/README.md) on its pinned dependency. Replaying the original two-clock projection with the updated verifier matched all graph files, inventories and control output. The 400-question audit checked 14,400 old rows, and the smaller replay checked 1,152. New rows in the public change file are relative to wide_day. Private caches retain the remaining rows. The [reach check](../../../scripts/ledger-first/clock_reach.py) uses all questions including ineligible scoring cases.
