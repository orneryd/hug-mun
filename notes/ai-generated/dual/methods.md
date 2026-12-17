# AI-generated methods · Two timelines and the prior action

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 293e11b · [Controls](fixtures.csv) 69d5087 · [Prior result](../occurrence/README.md) 1048cab · [Follow-up](history-plan.md) 234473f · [BEAM sources, versions and rights](../beam-full/methods.md) · [Input digests](../ledger-query/datasets.csv)

## Reading and writing

The [previous extraction](../occurrence/methods.md) supplied user clauses, assertions, attempted actions, intent, occurrence and signals. Two projections share one conversation scope. The [embedded probe](../../../evidence/chainprobe/main.go) links repeated lowercased [participant phrases](../../../scripts/ledger-first/event_frames.py) via NEXT_MENTION, including questions, plans and examples. NEXT_OCCURRED follows the previous occurrence keys. Both follow source order. A later report can describe an earlier real event. The ordering here cannot resolve that difference.

[Inference](../../../scripts/ledger-first/dual_infer.py) sees adjacent clauses from a single user turn with a reported first occurrence, each at most 360 characters. Rank a tried action with cues first, other attempts second, other cues third and goal alone last. Take up to eight per conversation with digest ties. This offline shortlist can depend on later candidates. The [history replay](../../../scripts/ledger-first/dual_history.py) is independent of that shortlist. Before processing each turn, it remembers the last reported occurrence per exact participant phrase in previous turns. Requests can look back without replacing that action. The cued variant also requires an attempt or goal, outcome or effect cue in the current clause. This is a Python simulation over frozen observations. The existing identity separation veto applies during retrieval and can use the completed conversation. Only the predecessor lookup is past-only.

[Lean](../../../evidence/identity/Dual.lean) admits a suggestion given adjacent distinct observations, one nonempty scope and turn in common, ordered nonoverlapping text spans with matching lengths, no separation flag, a reported occurrence and host support for the vote. A goal may point to a plan, report or uncertain statement. Other links need report intent and one matching cue in their class. Outcome and effect can coexist. The single vote can represent only one. The [host](../../../scripts/ledger-first/dual_graph.py) checks text against original positions. G maps to ATTEMPTED (action to goal), S/F/P/Z to RESULTED_IN (success, failure, partial or no change), C to CAUSED and N to abstention. Detailed labels stay in the proposal ledger. Even CAUSED is a hypothesis. The rule comparison sends a sole lexical candidate through the same gate. Fixture intent and separation are supplied, so the synthetic comparison tests attachment given those inputs.

The [17 checks](axioms.txt) cover scope, provenance conditions, admissible categories, abstention, conflict, direction, duplicate replay, time visibility and unchanged state reads. Three cover the predecessor specification, including invariance to appending later reports to a newest-first history and maximal turn given sorted input. Equal-turn ties in the replay use the last source position. Lean checks the formal model. It cannot validate the parser, truth, identity, causation, host flags, implementation equivalence or the source clock.

## Measurement

Reuse the [previous 96 search positions and exclusions](../occurrence/methods.md) in each of 100 conversations. [Selection](../../../scripts/ledger-first/dual_read.py) preserves direct matches and adds at most one hop per path. Current-turn links can be traversed either way. The history comparison goes backwards only. Source quotes can be loaded from the frozen records for missing neighbors. Render in source order without labels. All arms share the 16,000-character cap, rank function and direct quotes. Hit counts measure presence of any cited user turn per group. The [offline audit](../../../scripts/ledger-first/dual_audit.py) checks every prior packet and recorded field. Among 200 ordering and 200 update questions, 191 and 164 qualify respectively. Primary analysis excludes conversations 1 and 2 per split. Intervals resample paired conversations within split 10,000 times with seed 20261217. The 32 local questions have the additional [individual hybrid token ceilings](../ledger-clauses/mock.csv).

[Model setup](../ledger-first/methods.md) uses Qwen4 35B A3B GSQ RCO Q2_K_XL on Radeon for proposals and answers and Gemma 4 26B A4B IT UD-Q4_K_M on Mac for [whole-answer grading](../../../scripts/ledger-first/reader.py). Each uses llama.cpp chat completions directly through loopback, temperature 0, seed 20261217, thinking off, warm caches possible. No T3, Bifrost, Luna, paid inference or official scoring. Check loaded names and builds, without rehashing remote weights. Proposals use constrained decoding, 16 tokens. Answer and grade ceilings are 1,100 and 12 tokens. Reuse 42 of 64 requests per role in the first pair and all 64 in the second. No truncations or missing grades. The first score reconstruction omitted archived occurrence neighbors. Restoring the same lookup as selection fixed that error without changing prompts or rerunning models.

## Reproduction

Use Bash from Hug-Mun and the [previous pinned inputs, interpreters and local server variables](../occurrence/methods.md). O is the previous occurrence workspace. Set REV to either revision below. Keep raw sources, model output and review snippets private.

```bash
set -eu
umask 077
Q=$(mktemp -d)
R=$Q/report
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
mkdir "$LEAN_PATH" "$Q/source" "$R"
cp notes/ai-generated/dual/fixtures.csv "$R/"
for check in provisional frames occurrence dual; do sh "evidence/identity/check-$check.sh"; done
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party testing | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/dualprobe" "$G/main.go" "$G/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/dual_infer.py" "$F" "$O" "$V" "$Q"
"$P" "$D/dual_graph.py" "$Q" "$F" "$O" "$R"
"$P" "$D/dual_read.py" prepare "$Q" "$C" "$I" "$V" "$A" "$O" "$F"
"$P" "$D/dual_audit.py" "$F" "$B" "$C" "$I" "$V" "$A" "$O" "$Q" "$R"
for role in reader judge; do
 "$P" "$D/dual_read.py" "$role" "$Q" "$C" "$I" "$V" "$A" "$O" "$B"
done
"$P" "$D/dual_read.py" results "$Q" "$C" "$I" "$V" "$A" "$O" "$R"
"$P" "$D/dual_format.py" "$Q" "$R"
"$P" "$D/occurrence_history.py" "$Q/db" "$R"
```

## Release comparison

Rebuilt the [probe](../../../evidence/chainprobe/main.go) on [e50767a](https://github.com/orneryd/NornicDB/tree/e50767a95f96db85a4536309974d0d62d243c6d6) and the fetched [release/v1.5.6 head bb81ec8](https://github.com/orneryd/NornicDB/tree/bb81ec87a917a5160d7d723b345139645a974df4). Use a second fresh Q and R. Copy only synthetic.json, votes, pairs, dual and linked from the first Q before rerunning the graph, offline audit, results and controlled history commands. Compare stores, paths, proposals, coverage, summary and local score tables. Search and model inference are frozen for this comparison. This isolates graph ingestion and lookup. Prior occurrence quotes supplement missing neighbors. No production server, retrieval index refresh or release qualification is implied.

The [seven-step controlled history](../occurrence/history.csv) reproduced on the release head with 24/24 historical reads. Only this controlled channel uses trusted epoch writes. The new release passed TestTemporalMapParity and TestRelationshipConstraintsAfterAcknowledgement with the noui,nolocalllm tags in pkg/cypher and pkg/storage. The initial test-only archive lacked testing/ helpers. Restoring that directory from the same revision fixed setup. The Go probe passed tests with 90.4% statement coverage, race and vet on both revisions. The evidence module passed its own [checks](../../../evidence/README.md) at its separate dependency pin.

## Context sensitivity

The [additional test](support-plan.md) 607d393 followed inspection of the gains. [Bind](../../../scripts/ledger-first/dual_support.py) uses immediate source neighbors only within one user turn. Start with direct quotes. Follow the history ranking, emitting each history-only neighbor followed by its preceding and following clauses if unseen. Stop at the same character limit. This can displace other quotes and can truncate a bundle. Position deduplication is exact within the packet. Different positions could still contain the same text.

[Unique source sets](unique.csv) collapse only identical sets of possible turns within a valid ordering question. Different groups with overlapping alternatives can still count independently. The original benchmark labels and [raw counts](coverage.csv) remain unchanged. The [link spot check](review.csv) used digest order with no question or grade attached to each pair. The reviewer had access to running model logs. All inspections are exploratory and lack independent annotation.
