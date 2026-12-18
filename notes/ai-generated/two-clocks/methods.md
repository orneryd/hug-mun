# AI-generated methods · Two clocks

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 1fe6bf9 · [Earlier study](../relations/methods.md) 3973620 · [BEAM provenance and rights](../beam-full/methods.md) · [Input hashes](../ledger-query/datasets.csv) · [Previous model decisions](../chain-context/links.csv)

## Ingestion

The [extractor](../../../scripts/ledger-first/clock_dates.py) checks frozen input and parser hashes, then reuses the [occurrence classifier](../occurrence/methods.md). It reads user text in conversation order. It uses no BEAM calendar metadata, questions or labels. A report turn is a position, not a wall-clock timestamp. A civil day is a Gregorian ordinal. The recognizer accepts ISO dates and English named months with year. Relative days need an explicit same-report date for today. It excludes several reference-date prefixes. Invalid calendar dates, competing anchors and unresolved offsets can suppress a match. It cannot resolve arbitrary ranges, quoted documents or the role of a date.

Local requires one distinct resolved day within the clause. Wide can inherit the unique day of a turn if the clause has no recognized date expression. The track key combines conversation, folded participant span, existing [identity assignment](../provisional/methods.md) or absence, and one occurrence field. This offline identity view can include later information. Literal equality is provisional. A track can combine unrelated events. Admission replay uses the first witness per day, leaving other observations in the base graph. A revision needs a correction prefix, matching nonempty action, matching track and day, a later turn and a pointer to the latest accepted claim. The host proposes that pointer. It cannot establish the speaker's intended referent.

## Storage and proof boundary

The [runner](../../../scripts/ledger-first/clock_graph.py) sends each proposal and earlier accepted track to the compiled [Lean selector](../../../evidence/identity/ClocksMain.lean). The [Go harness](../../../evidence/chainprobe/timeline.go) builds isolated in-memory NornicDB graphs from accepted reports. It checks each source turn, inserts effective-day slots with claim versions and creates key constraints, an index and two grouped **temporal.epoch** constraints. Both intervals are half-open. PRECEDES connects adjacent slots in day order. SUPERSEDES points from a newer version to its predecessor. These are ordinary graph edges. The trusted single-unit input stays separate. No native edge-to-edge extension was needed.

The [Cypher read](../../../evidence/chainprobe/state.cypher) filters versions by report cutoff, then picks the latest visible effective day at or before the requested day. Filtering slots by their final end date would hide the earlier state before a late report was known. This is application history imported in one batch. See orneryd, [NornicDB temporal decisions and compatibility](https://github.com/orneryd/NornicDB/blob/bb81ec87a917a5160d7d723b345139645a974df4/docs/temporal-patterns/index.md#L35-L53), accessed 17 December 2026. Database commit history cannot reconstruct original report turns from this batch.

The [17 theorems](../../../evidence/identity/Clocks.lean) cover ordered tracks, explicit current-version replacement, distinct relations, cutoff bounds, maximality, historical invariance, exclusion of superseded winners and adjacency after an intervening day. They assume correct host evidence and per-track inputs. They establish neither linguistic accuracy nor database correctness. An initial proof draft failed on simplification and a tactic. The final [axiom inventory](axioms.txt) passed the standard allowlist. The first Go test failed because the probe lacked a separate report input.

For each accepted claim check the day at its turn, the turn before and the last turn on the track, deduplicating identical requests. Verify the original evidence string, claim ID and day. All 711 local and 2,604 wide [read checks](graphs.csv) agreed with Lean and Python. Counts include shared cases. Check the stored adjacency against sorted slots and Lean. The final projection is a snapshot. Historical reads use the two cutoffs, never the final edge list as a past view. Empty projections need no database. The [synthetic control](control.json) separately tests a full 9 by 9 grid and rejected revisions.

## Evidence comparison

The [reader](../../../scripts/ledger-first/clock_read.py) replays together_history, 96 frozen search positions, one-hop expansion in either direction, direct evidence first, prior ranking and quoted text in report order. Report neighbors use the same founding observations in report order. Day neighbors use stored PRECEDES. Revision uses SUPERSEDES alone. Combined uses both. A historical quote stays available as evidence. No live answerer or judge ran. The direct Qwen4 35B llama.cpp endpoint supplied template and tokenizer checks for the same 32 caps. No paid requests.

The [audit](../../../scripts/ledger-first/relation_audit.py) matched all 28 old arms on all 400 questions at 16,000 characters and again on 32 individually capped questions. It scores presence of cited source groups on 191 eligible ordering questions and all required numbers in cited evidence on 164 eligible updates. The primary subset excludes conversations 1 and 2 per split. Paired 95% intervals resample conversations within split 10,000 times with seed 20261217. All observed differences are zero. These intervals cannot establish equivalence on new conversations. Changed rows are relative to the previous baseline. Private records retain the complete outputs.

[Reach](../../../scripts/ledger-first/clock_reach.py) is a post hoc check of direct hits, including questions excluded from scoring. The [Codex review](review.csv) examines the first eight unique reversal digests and additionally both local reversals. No eligible correction existed. Reviews are exploratory, without independent annotation. Digest prefixes refer to [links](links.csv). Review excerpts remain private.

## Reproduction

Use the [previous environment and prerequisites](../relations/methods.md#reproduce) with Python 3.12 and Lean 4.23.0. X now denotes the completed relations workspace. Keep the previous workspaces, model settings and corpus private. From Hug-Mun run the following in Bash.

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
for test in provisional frames occurrence dual context relations clocks; do sh "evidence/identity/check-$test.sh"; done
cp "$LEAN_PATH/clocks-axioms.txt" "$R/axioms.txt"
REV=bb81ec87a917a5160d7d723b345139645a974df4
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/dualprobe" "$G/main.go" "$G/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/clock_dates.py" "$Q" "$F" "$V" "$O"
"$P" "$D/clock_graph.py" "$Q" "$R"
"$P" "$D/clock_read.py" prepare "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O"
for mode in coverage capped; do
 "$P" "$D/clock_read.py" "$mode" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$R"
done
"$P" "$D/clock_reach.py" "$Q" "$F" "$R"
```

The [pinned build](https://github.com/orneryd/NornicDB/tree/bb81ec87a917a5160d7d723b345139645a974df4) passed the probe test, race and vet checks. A second extraction and projection matched the first. After the branch advanced, a fresh probe test and projection on [164e2057](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5) matched graph files, inventories and controls byte for byte and passed all read comparisons. Both probe tests reported 90.8% statement coverage. Search was frozen and the packet audit used the first projection. The separate [Go evidence module checks](../../../evidence/README.md) passed on its pinned dependency. All 55 Python tests passed.
