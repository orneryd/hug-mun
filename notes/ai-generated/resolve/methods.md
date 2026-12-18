# AI-generated methods · History, references and typed questions

Codex · 17 December 2026 · Exploratory · Independent review pending

[Identity protocol](protocol.md) 24b6913 · [Reference protocol](questions.md) 326f9bc · [Hug-Mun baseline](../entity-first/methods.md) a443212 · [BEAM sources, access and splits](../beam-full/methods.md) · [Dataset hashes](../ledger-query/datasets.csv)

## Frozen search and history replay

Use orneryd [NornicDB 164e2057](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5) and the previous [source and ranking digests](../entity-first/stores.csv). The same BGE-M3 hybrid search hits, direct 96 positions and original heads are replayed. No search reranking, fresh embeddings or changes to the engine. Each [rebuild](../../../evidence/chainprobe/timeline.go) uses a private in-memory graph. The [projection](../../../scripts/ledger-first/resolve_graph.py) checks the new paths independently against recorded points. Only earlier positions in the original four-position window and same new partition as its head can remain. This can remove evidence and free space for other candidates. It cannot recover an entity absent from the shortlist.

[Selection and prompts](../../../scripts/ledger-first/resolve_infer.py) used 88 dated and 399 other recurring keys across 100 conversations. The final four mentions plus any earlier dated positions supply 1,349 observations. Of 38,810 repeat observations in the original index, [862 decisions](resolution.csv) were classified, 215 within dated keys. Sampling, initial identity and date assignment are offline. A selected mention sees the most recent two quotes in each of up to three recent histories in its original key. Quote length above 190 characters triggers cropping. No question or grading label enters these requests. This cannot join different keys. The stricter arm uses the same proposed histories, then requires two shared non-noise tokens or a shared alphanumeric identifier with the most recent selected quote. It is a filter on accepted links, without a second inference pass.

The direct Radeon llama.cpp server reported Qwen4-35B-A3B-GSQ-RCO-Q2_K_XL-00001-of-00002.gguf and build b13145-efa8709c5. Its request alias refers to a different model name. The checks use the reported file and build, without hashing weights. [Decoding settings](../../../scripts/ledger-first/dual_infer.py) were temperature 0, seed 20261217, no thinking, 16-token ceiling, constrained single letter. All 862 + 12 identity calls and 24 reference calls were local, serial, unbatched, with no paid calls. Replay checks saved request digests and completion status. No model was asked for BEAM answers or grades.

Qwen linked 379 mentions, called 413 related, 65 unclear and five distinct. The stricter rule linked 323. [Partition counts and hashes](graphs.csv) sum to 970 and 1,026 groups. Only 6/12 [synthetic identity labels](synthetic.csv) matched exactly. Reducing to attach versus separate gave 10/12, including one false attachment and one missed attachment. Codex inspected the lowest 24 decision digests in [review.csv](review.csv) without displaying vote labels alongside the quotes. Fourteen appeared weak or generic. This is a qualitative review with prior exposure, without independent adjudication.

## Retrieval and query diagnostics

The [paired replay](../../../scripts/ledger-first/resolve_read.py) matched all 30,000 inherited rows plus 2,400 under the earlier individual token ceilings. The 16,000-character budget and quote ranking stayed fixed. [Changed rows](coverage-changes.csv) and [capped changes](capped-changes.csv) omit packets identical to their corresponding hybrid control. Of 200 ordering and 200 update questions, 191 and 164 respectively qualified under the previous source and number rules. The primary subset excludes conversations 1 and 2 per size. [Intervals](intervals.json) resample paired conversations within each size 10,000 times with seed 20261217. These intervals describe this corpus with prior exposure. No adjustment for multiple comparisons. [Loss tracing](../../../scripts/ledger-first/resolve_loss.py) is post hoc and uses evaluation labels only after retrieval.

The [follow-ups](../../../scripts/ledger-first/resolve_refs.py) use synthetic objects and one preceding sentence or none. The model proposes an ID. The host replaces only the pronoun when the proposal uniquely agrees with the visible names. [Literal-only comparison](bindings.csv) and database reads were added after inspecting the votes. A regression test showed substring matching could confuse “retired bike” with “red bike”. Requiring word boundaries left all saved controls unchanged. Homonyms and negation remain open.

[Tokenization and planning](../../../scripts/ledger-first/resolve_questions.py) use explicit quoted names, optional ISO date, fixed spacing and seven question patterns. A registry supplies all exact matches per name. The [probe](../../../evidence/questionprobe/main.go) permits only embedded read templates. Fixtures call db.retrieve on each bound key using equal lexical and vector weights, RRF constant 60, no fallback and the same synthetic vector (0.6, 0.8) for all questions. Membership is necessary, rank never establishes identity. Multiple anchors issue separate lookups before one parameterized graph read. The [15 checks](../../../scripts/ledger-first/resolve_checks.py) assume explicit completeness and return no answer when that assumption is withdrawn.

| Requested operation | Required records | Read and decision |
|---|---|---|
| Mention history | Source, report turn and position | [Reports](../../../evidence/questionprobe/reports.cypher) ordered by report position |
| Event history | Confirmed event, effective day | [Events](../../../evidence/questionprobe/events.cypher) ordered by day |
| State on a day | State changes and correction visibility | Latest eligible day, abstain on competing values |
| Return date | Dated return | Require one eligible row |
| Mention count | Complete turn history | [Distinct turns](../../../evidence/questionprobe/count.cypher) |
| Elapsed days | Two distinct milestones | One date each, absolute difference |
| Cause | Explicit causal claim | No inference from chronology |

All reads assume a single scope and an Entity linked by ASSERTS to claims. Claim.turn is the first visible turn and Claim.until is an exclusive correction cutoff. Claim.day is the effective day when known. The model assumes persistent states until a subsequent change. This fixture schema does not extract arbitrary state changes from conversation.

[Routing](routing.csv) uses only question text and a first-match word heuristic. The [operation counts](archetypes.csv) are suggestions. [Post hoc checking](route-check.csv) compares only report order with BEAM labels. A separate diagnostic supplies every question's frozen hybrid keys to the same report template on the Qwen-partitioned paths. It bypasses binding to test retrieval only. All 47,840 key appearances and 78,284 returned rows across 2,000 reads agreed with expected report ordering. No direct BEAM answer is certified.

## Proof and verification limits

[Ten identity theorems](resolution-axioms.txt) in [Resolution](../../../evidence/identity/Resolution.lean) cover same scope and topic, strict earlier position, allowed choice, bounded history, witness requirement, separation and list preservation. [Twelve question theorems](questions-axioms.txt) in [Questions](../../../evidence/identity/Questions.lean) cover the token grammar, unique binding, template selection, fail-closed cases and equivalence of abstract row filters. The emitted templates are embedded verbatim. These proofs assume correct inputs. They do not verify raw language interpretation, quote extraction, registry completeness, actual Cypher execution, sorting, arithmetic or database correctness. The fixtures exercise those implementation boundaries separately.

The comparison graphic uses the [earlier keyword and Luna run](../beam-full/README.md) at 1M, 60.81% mean credit on 700 questions. Separate reports by [Mastra, Observational Memory, BEAM-1M](https://mastra.ai/research/observational-memory-beam) and [past.dev, BEAM accuracy by history size, September 29 run](https://past.dev/benchmarks) give 80.6% and 90.65% respectively, accessed 17 December 2026. See the [annotation audit](../update-choice/published.md) before comparing. These are different answer settings. Neither figure measures the identity filter.

## Reproduction

Follow the [previous environment](../entity-first/methods.md#reproduction) with its P, N, F, U, C, I, V, A, O and B. Set E to the completed entity-first workspace with all links intact. Use Bash, Python 3.12, Lean 4.23.0, Go 1.27.4 and the same private local endpoint. Run from Hug-Mun. Preserve the private workspace for repeated reads.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
H=$PWD/evidence/questionprobe
Q=$(mktemp -d)
Y=$Q/results
mkdir "$Y" "$Q/build" "$Q/source"
ln -s "$E" "$Q/previous"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
for unit in provisional frames occurrence dual context relations clocks roles entity resolution questions; do
 sh "evidence/identity/check-$unit.sh"
done
cp "$Q/build/"{resolution,questions}-axioms.txt "$Y/"
REV=164e2057b8ca4a3f3b9f1d22ad592ac0366278e5
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 for pkg in "$G" "$H"; do
  go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$pkg"/*.go
  go test -tags noui,nolocalllm -mod=readonly -count=1 -race "$pkg"/*.go
  go vet -tags noui,nolocalllm -mod=readonly "$pkg"/*.go
 done
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/probe" "$G/main.go" "$G/timeline.go"
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/ask" "$H/main.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/resolve_checks.py" "$Q"
"$P" "$D/resolve_infer.py" "$Q"
"$P" "$D/resolve_refs.py" "$Q" "$Y"
"$P" "$D/resolve_graph.py" "$Q" "$Y"
args=("$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O")
"$P" "$D/resolve_read.py" prepare "${args[@]}"
for mode in coverage capped; do
 "$P" "$D/resolve_read.py" "$mode" "${args[@]}" "$B" "$Y"
done
"$P" "$D/resolve_questions.py" "$Q" "$F" "$Y"
"$P" "$D/resolve_loss.py" "${args[@]}" "$B" "$Y"
```

The first chain test failed before rewalk support existed. Initial Lean checks required proof, include-path and inventory-order corrections. Final runs passed both proof inventories, 67 Python tests, 15 query fixtures, focused release-source tests, race and vet. Focused Go statement coverage was 90.4% for chainprobe and 88.9% for questionprobe. The [separate module checks](../../../evidence/README.md) passed at the module dependency. The 24 review labels were assigned manually by Codex. Replays after formatting and the name-boundary fix matched the original routing, binding and loss hashes.
