# AI-generated methods · Four relations

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 02cb724 · [Previous run](../chain-context/methods.md) ff24b59 · [BEAM sources and rights](../beam-full/methods.md) · [Dataset hashes](../ledger-query/datasets.csv) · [Frozen Qwen votes](../chain-context/links.csv)

## Evidence contract

Each endpoint is an observation anchored to a nonempty source span. [Lean](../../../evidence/identity/Relations.lean) requires one conversation, one turn, distinct IDs, consecutive recording positions, ordered nonoverlapping spans with matching lengths, and no host separation flag. The [host](../../../scripts/ledger-first/relation_graph.py) verifies source positions, checksums, text and sequence. The previous separation veto uses a completed identity view. No pair in the screened population triggered it. This is an offline experiment.

| Relation | Additional evidence | What the reader can conclude |
|---|---|---|
| CO_MORBID | None beyond the local pair contract | These clauses were reported together. Neither event need have occurred. |
| PRECEDES | Two reported occurrences, forward order cue and no reverse cue | The text suggests an earlier and later event. |
| RESULTED_IN | A reported occurrence, report intent for the second clause and one recognized outcome | The speaker appears to report success, failure, partial success or no change. |
| CAUSED | A reported occurrence, report intent for the second clause, causal attribution cue and no reverse cue | The speaker appears to attribute a consequence to the action. |

The three directed kinds also require absence of an uncertainty flag. Only CO_MORBID has symmetric meaning. The [probe](../../../evidence/chainprobe/main.go) stores one edge per type in source direction and checks incoming and outgoing traversal against both source neighbors. A pipe-separated set in the harness serializes multiple edges. No relationship targets another edge. PRECEDES between observations is separate from the older trusted timeline between state slots. There are no new epoch writes. References follow reporting order even if real events were reported out of order.

[Fourteen theorems](axioms.txt) check the assignment criteria, distinct types, source requirements, separation, uncertainty, absent cues, historical visibility and isolation of trusted state. The [compiled selector](../../../evidence/identity/RelationsMain.lean) classified all screened pairs. It proves no linguistic truth. Source times, cue flags, identity evidence and parser decisions remain host assumptions. The no-duplicates theorem applies to types within a single projection. It does not deduplicate repeated statements. [Tests](../../../scripts/ledger-first/test_relations.py) include 16 language controls and 128 combinations of flags.

## Comparison

[Scan](../../../scripts/ledger-first/relation_graph.py) replays the prior observation stream and verifies the original 699 pairs. It also checks all adjacent user clauses for explicit order, outcome or cause cues. The [inventory](inventory.json) distinguishes additional screened pairs from those that qualified for a directed link. Exact duplicate text counts compare both unmodified clause strings. The previous Qwen votes were frozen. The new typed policy uses lexical cues. A separate confirmed comparison intersects explicit results or causes with agreement from Qwen. The prior model has no PRECEDES category. No new generation calls were made.

[Retrieval](../../../scripts/ledger-first/relation_read.py) keeps 96 search positions and one-hop expansion from direct matches in either direction. Direct matches are first. Evidence consists only of original quotes in source order. Neither edge labels nor evaluation references enter the packet. Deduplicate by observation position. Controls keep the previous overlap, outcome, impact and position ranking. The history suffix adds the earlier-action lookup to both sides. Each named type selects that edge alone on the matched 699. Claims combines the three directed types. Together combines all four. Extended claims includes additional directed links from the wider scan. Extended combines these with all matched co-reports. It does not admit unsampled co-reports solely because a cue matched before validation.

The union on the original 699 is necessarily the co-report set. Reproducing the earlier adjacency arm checks the implementation, not a new gain. Because both endpoints come from the same turn, a direct match already covers that source. Expanding it can expose a missing number or displace other evidence. We separately checked the study-time example and inspected the [eight lowest pair digests per directed kind](review.csv) without benchmark labels. This is a Codex reading, not independent annotation. Repeated examples and prior studies make these exploratory comparisons.

The [audit](../../../scripts/ledger-first/relation_audit.py) verifies all ten previous arms for every question and checks the prior [400-question](../chain-context/coverage.csv) and [32-question](../chain-context/capped.csv) tables field for field. The 400 questions retain the 16,000-character cap. The 32 also retain the original individual token ceilings using the Qwen4 35B tokenizer via direct llama.cpp. The primary subset excludes conversations 1 and 2 of each split. [Intervals](intervals.json) resample paired conversations within split 10,000 times with seed 20261217. The diagnostic measures necessary numeric fields and presence of a cited turn, not answers or causation. Only [changed full packets](coverage-changes.csv) and [changed token-capped packets](capped-changes.csv) have new public rows. All other records equal the baseline identified in the corresponding summary. Raw source text and full outputs stay private.

## Reproduce

Use the [earlier environment](../chain-context/methods.md), including its Python 3.12, Lean 4.23.0 and protected local reader variables. X is the earlier chain-context workspace and U the dual workspace. Run Bash in Hug-Mun with a fresh Q. N is a clone with the [pinned release](https://github.com/orneryd/NornicDB/tree/bb81ec87a917a5160d7d723b345139645a974df4).

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
Q=$(mktemp -d)
R=$Q/report
mkdir "$R" "$Q/source" "$Q/build"
ln -s "$X" "$Q/previous"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
for test in provisional frames occurrence dual context relations; do sh "evidence/identity/check-$test.sh"; done
REV=bb81ec87a917a5160d7d723b345139645a974df4
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/dualprobe" "$G/main.go" "$G/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/relation_graph.py" "$Q" "$F" "$O" "$U" "$V"
"$P" "$D/relation_audit.py" inspect "$Q" "$R"
"$P" "$D/relation_read.py" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O"
for mode in coverage capped; do
 "$P" "$D/relation_audit.py" "$mode" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$R"
done
```

The old harness rejected multiple relations in the new test. The first proof draft failed on case reduction and a list lemma. The final checks passed with the standard axiom allowlist. The focused Go probe passed test, race and vet with 90.6% statement coverage in the test run. The Go evidence module passed its [separate checks](../../../evidence/README.md). The Python suite passed 52 tests. A separate replay matched all 699 original records and their shortlist pool sizes.
