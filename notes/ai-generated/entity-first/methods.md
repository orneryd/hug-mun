# AI-generated methods · Hybrid entity traversal

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 6fd89ec · [Unbatched input study](../date-roles/methods.md) 56ce4f6 · [BEAM provenance, rights and splits](../beam-full/methods.md) · [Source hashes](../ledger-query/datasets.csv) · [BGE-M3 input construction](../beam-m3/methods.md)

## What was frozen

The [builder](../../../scripts/ledger-first/entity_inputs.py) checks all 1,311 individual Qwen4 35B predictions, input hashes and role decisions. It reuses the checked single-pair variant only. The new graphs use no batched vote. The audit also replays the old comparison arms. No answer or judge request was made. The 230 accepted claims remain fixed. No ingested event is redated. The prior offline identity assignments can reflect later information. This study uses the final snapshot only.

The prior [clause search](../../../scripts/ledger-first/timeline.cypher) used full text. This study keeps the same 96 direct positions, old ranking and earlier expansions. It adds a second search over entities before walking their paths. The same entity shortlist supplies each head-only and longer traversal. This holds the evidence ceiling fixed while adding retrieval work. It does not compare equal latency or equal numbers of candidates.

For each conversation the index includes all earlier occurrence candidates with a participant span. A provisional key combines conversation, case-folded literal participant and prior identity assignment or absence. This yielded 69,118 mentions across 30,135 keys. The indexed text uses the existing Porter-stemmed participant phrase or its raw form if empty. The indexed vector is the normalized mean of distinct source report vectors for that key. These are contextual proxies, not embeddings of canonical entities. The prior BGE-M3 cache embeds up to 2,200 characters of user text and 240 of the following assistant reply. The builder checks the cache fingerprint, shape, unit norms and original question order. Assistant snippets may influence ranking. Only user quotes are returned.

## Search and graph

We compiled the [probe](../../../evidence/chainprobe/timeline.go) against orneryd [NornicDB release/v1.5.6 at 164e2057](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5), accessed 17 December 2026. See [callDbRetrieve and runSearchRequest](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/pkg/cypher/call_rag.go#L185) and [search.Service.IndexNode](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/pkg/search/search.go#L2968). Each scope has a fresh in-memory store. Only Entity nodes are submitted to the search index. The [Cypher call](../../../evidence/chainprobe/entity.cypher) uses question stems, question vector, equal weights, reciprocal rank constant 60, candidate target 96 and limit 24. Reranking and fallback are disabled. The lexical and dense controls separately call the native search service on the same index with one channel, default channel settings and the same limit.

We queried all 20 questions per conversation before joining evaluation labels. Across 2,000 lookups, the [check](../../../scripts/ledger-first/entity_check.py) reproduced all 47,840 returned RRF scores exactly by summing 1/(60 + rank) for each nonzero rank. Both channels contributed to 18,321 hits. No fallback was reported. [Inventories](stores.csv) record counts and hashes. All rankings were frozen for comparison. Fresh rebuilds can vary at ties.

The harness follows NornicDB storage adjacency from each retrieved Entity in the same database, after the Cypher search. It uses the previous grouped epoch constraints. Each field points to its latest slot. At each slot the reader selects the claim without a newer SUPERSEDES edge and follows ASSERTED_IN to the original observation. Traversal follows incoming PRECEDES edges, newest day first. The report route starts at the latest observation and follows incoming NEXT_OCCURRED edges, newest turn and offset first. A maximum of four positions per field includes the head. Only report order is known for that route. No new database primitive or single fused Cypher operator is assumed.

The [Lean selector](../../../evidence/identity/Entity.lean) verifies rank, head, length, participant, field, scope, report cutoff, uniqueness, descending order, positive days and current-version flags on the dated route. Report steps carry no day. Python reconstructs the expected heads, version selection and exact paths from source records and checks the actual storage walks before invoking Lean. Across all channels, including repeated paths, 120,532 report paths and 2,059 dated paths passed. The [ten proofs](axioms.txt) assume correct host evidence. They do not prove identity, relevance, correct database implementation or historical visibility of an earlier snapshot. The controlled [bike test](../../../evidence/chainprobe/entity_test.go) separates report order, late claims and current versions.

## Comparison

The [reader](../../../scripts/ledger-first/entity_read.py) keeps direct matches first and ranks deduplicated additions with the prior quote ranker. Entity rank selects the shortlist. It does not replace the existing quote order. The 16,000-character cap applies to all arms. All 24,000 previous records across 400 questions and 1,920 across the 32 earlier token ceilings matched field for field. Direct llama.cpp on Radeon was used only for the prior Qwen tokenizer and template. No paid calls. The [full changes](coverage-changes.csv) and [capped changes](capped-changes.csv) are relative to isolated_combined. Missing rows equal that reference. A separate [post hoc check](../../../scripts/ledger-first/entity_budget.py) describes actual occupancy.

The same 191 ordering and 164 numeric-update questions qualified for the respective metrics. The primary split excludes conversations 1 and 2 per size. [Intervals](intervals.json) resample paired conversations within size 10,000 times, seed 20261217. The date comparison was primary. Report history and channel differences are exploratory, without multiplicity correction. [Path reach](reach.csv) includes all 400 questions, before evidence packing. The [review sample](../../../scripts/ledger-first/entity_reach.py) takes up to eight lowest unique digests per hybrid route for older positions outside the direct set, without answer labels. Only two distinct dated pairs qualified. Ratings are Codex interpretations, without independent review.

## Reproduction

Use the [previous environment](../date-roles/methods.md#reproduction) and Python 3.12. Set R to the completed date-role workspace with its earlier links intact, M to the BGE-M3 workspace containing cache, N to the NornicDB clone and P to Python. Use the prior F, O, V, U, C, I, A and B directories. Run in Bash from Hug-Mun with Lean 4.23.0 available. Keep the private model connection and source artifacts out of Git.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
Q=$(mktemp -d)
Y=$Q/results
mkdir "$Y" "$Q/build" "$Q/source"
ln -s "$R" "$Q/previous"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
for test in provisional frames occurrence dual context relations clocks roles entity; do
 sh "evidence/identity/check-$test.sh"
done
cp "$Q/build/entity-axioms.txt" "$Y/axioms.txt"
REV=164e2057b8ca4a3f3b9f1d22ad592ac0366278e5
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/probe" "$G/main.go" "$G/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/entity_inputs.py" "$Q" "$F" "$O" "$V" "$B" "$M"
"$P" "$D/entity_search.py" "$Q"
"$P" "$D/entity_check.py" "$Q" "$Y"
"$P" "$D/entity_reach.py" "$Q" "$F" "$Y"
"$P" "$D/entity_read.py" prepare "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O"
for mode in coverage capped; do
 "$P" "$D/entity_read.py" "$mode" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$Y"
done
"$P" "$D/entity_budget.py" "$Q" "$Y"
```

The first probe test failed to compile before entity support existed. An initial Lean identifier was reserved and the input builder initially lacked its import order and cache path. Final runs passed the proof inventory, 63 Python tests, focused release probe tests at 90.3% statement coverage, race and vet. The separate [Go module checks](../../../evidence/README.md) passed on the module dependency. The affected package was rechecked after adding a missing or forked current-version test.
