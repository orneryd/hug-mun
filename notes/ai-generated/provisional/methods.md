# AI-generated methods · Provisional identity

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) committed at ce7ce9b on top of 84d9869 · [BEAM versions, licenses and data](../beam-full/methods.md) · [Original release replay](../ledger-query/reproduce.md) · [Prior control](../ledger-identity/methods.md) · [Model files, templates and evaluator](../ledger-chain/methods.md)

## Contract

The [Lean program](../../../evidence/identity/Graph.lean) executes the [revision policy](../../../evidence/identity/Provisional.lean). The host fixes a source table per conversation, owner and kind. A source has a local ID, digest, observation day and first known sequence. The host must maintain the mapping, authenticate the source and all attestations, and submit a complete, ordered stream. Lean checks uniqueness and nonempty fields. It does not recompute digests, authenticate claims or guarantee durable writes.

Accepted revisions have increasing recording sequence, nonempty reason, valid half-open effective interval and one or more distinct edits to sources already seen. One invalid edit rejects the revision. Earlier or equal sequence numbers are ignored, even if a late submission would have changed history. The host must retain raw arrivals and resubmit genuine corrections with new sequence numbers. The retained log contains accepted revisions only.

At an effective time and knowledge cutoff the latest applicable edit for each mention wins. A match requires the same group key and the same named flag. A verified name requires the [previous resolver](../identity-minimum/methods.md) to select one ID for this exact source, day and context. Nothing here authorizes state writes. In a fixed registry, starting empty, every visible named answer has supporting evidence. Every earlier read up to the prior recording watermark stays stable across arbitrary later batches. A different effective day can yield a different answer. Equality forbids a common intermediate mention between separate groups at the same snapshot. These claims do not cover other graph edges.

[19 theorem dependencies](axioms.txt) were checked with Lean 4.23.0, warnings as errors, alongside 16 admission and 21 minimum-evidence checks. [Tests](../../../scripts/ledger-first/test_provisional.py) include future mentions, stale revisions, duplicate sources, wrong attestations, risky language and multiple traversal origins. No proof covers the Python extraction, the database or natural-language truth.

## Actual observations and interventions

The [importer](../../../scripts/ledger-first/provisional.py) uses the [existing anchor and risk rules](../../../scripts/ledger-first/identity.py) on 806,668 frozen parsed user spans. Only an explicit possessive actor or target in the same affirmative report can qualify. We retained 11,693 mentions in 1,645 repeated kinds across 100 conversations. Report position is a proxy for both clocks during automatic import. Generic mentions initially share a group. A first descriptor can absorb them. A second distinct one separates them individually. Risk cues isolate the mention and start a new segment. All automatic targets remain tentative.

A Python reference compared 4,204 snapshots with Lean and checked retained sequences. Only the latest partition was projected into fresh [NornicDB stores](../../../evidence/chainprobe/main.go) with 6,270 NEXT_MENTION links. Every graph row read was compared with an independent in-memory expectation. A second import matched all 500 JSON files byte for byte. The log lives in Hug-Mun. Historical database checks reconstruct a projection rather than relying on native database time travel.

Separately, the [intervention](../../../scripts/ledger-first/provisional_history.py) takes the first two mentions in the first eligible track per conversation. It supplies synthetic A/A, then B for the second mention for two effective ticks, then restores A. Seven Lean windows include earlier knowledge and both interval boundaries. Retry must yield an identical result. Four two-mention graph reconstructions check both directions and exact quotes per pair. Of 92 pairs, 63 began linked. The first run incorrectly expected a pair in every conversation. It failed after processing all eligible pairs. The rerun checked all 100 against the manifest and recorded eight explicit exclusions. No intervention entered the scored graphs.

## Comparison

Use the same [96 frozen candidates](../ledger-query/datasets.csv), [priority and rendering](../../../scripts/ledger-first/chain_read.py) and 16,000 characters. [Selection](../../../scripts/ledger-first/provisional_read.py) adds immediate cross-report neighbors. Compare the previous literal-plus-alias union with literal-plus-provisional. The split arm also excludes literal hops between tracked, same-kind mentions assigned different groups unless an allowed origin remains. Direct search hits survive. The open arm omits this exclusion. Neither filter restricts every possible path through the graph.

The [audit](../../../scripts/ledger-first/provisional_audit.py) matched all 400 prior packets by SHA and checked every prior metric. Apply [prior exclusions](../ledger-chain/methods.md). Ordering omits eight ambiguous cases and one missing case. Update labels exclude ten unlabeled, nine overlapping and one ambiguous case. Of the 180 remaining updates, 164 have testable reference numbers. Seeing a number does not verify scope, units or selection. A clause from a cited report counts for group coverage even if that clause is irrelevant. Primary analysis omits the first two conversations per split. Both arms tied on all measures, including primary update visibility of 133/151. The open arm changed 35 packets. Resampling conversations within split 10,000 times with seed 20261217 gave zero-width paired intervals at zero for these unchanged counts. This describes this sample alone.

After scoring, we counted missed groups with any cited report containing a tracked mention and those sharing a current group with any direct hit, ignoring text limits. These are optimistic counts for same-group traversal from initial hits. We did not expand queries, mix in other hops or send this information to the reader.

For the separate local trial use [the earlier hybrid token limits](../ledger-clauses/mock.csv) and character cap together. Alternate arm order. [Requests](../../../scripts/ledger-first/reader.py) use Qwen4 35B A3B and Gemma 4 26B A4B with the prior pinned files, builds, prompt, sampler, role separation and seed. Rechecked local Gemma SHA and both servers’ model filenames and builds. Remote weights were not rehashed. Reused 49 exact requests per role from previous chain trials and ran 15 fresh per role. [Checks](../../../scripts/ledger-first/provisional_results.py) verified actual token usage and equality of answers and grades for identical prompts. All 64 grades valid, no truncations. The only credit change was 100K-02 question index 11, with one additional clause and 15 extra input tokens. Both answers included the reference number. Grades can reflect wording. The same split-stratified resampling applies to paired credit.

## Reproduce

In Hug-Mun use the [prior environments and Lean distribution](../ledger-identity/methods.md). Set N to the NornicDB clone, P to the absolute environment Python, B to the private BEAM workspace, F to the release replay, C to the chain run including cross, and I to the alias run. Set the [local server variables](../../../scripts/ledger-first/reader.py). Raw text, requests, the private revision logs and weights stay out of Git.

```bash
set -eu
umask 077
Q=$(mktemp -d)
R=$Q/report
A=$PWD/evidence/chainprobe
D=$PWD/scripts/ledger-first
export LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=3
mkdir "$LEAN_PATH" "$Q/source" "$R"
sh evidence/identity/check-provisional.sh
cp "$LEAN_PATH/provisional-axioms.txt" "$R/axioms.txt"
git -C "$N" archive e50767a95f96db85a4536309974d0d62d243c6d6 \
  go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$A"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/chain" "$A/main.go" "$A/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/provisional.py" "$F" "$Q"
"$P" "$D/provisional_audit.py" "$F" "$B" "$C" "$I" "$Q" "$R"
"$P" "$D/provisional_history.py" "$Q" "$F" "$R"
"$P" "$D/provisional_read.py" prepare "$Q" "$C" "$I" "$F"
"$P" "$D/provisional_read.py" reader "$Q" "$C" "$B"
"$P" "$D/provisional_read.py" judge "$Q" "$C" "$B"
"$P" "$D/provisional_results.py" "$Q" "$C" "$I" "$R"
```
