# AI-generated methods · Event frames

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) at d34ae73 · [Audit supplement](review-plan.md) at cfbbb2f · [Baseline](../provisional/methods.md) at e22934d · [BEAM data, rights and versions](../beam-full/methods.md) · [Parse hashes](../ledger-query/datasets.csv) · [Toolchain](../ledger-identity/methods.md)

## Ingestion

[Host extraction](../../../scripts/ledger-first/event_frames.py) reads only source text and frozen [spaCy fields](../../../scripts/ledger-first/observations.py). Each provisional event has a conversation, turn and offset, original span, parser mode, action lemma and a participant with an offset. Prefer the target over the actor. A measurement can instead take a subject from a prepositional phrase following a property. Only one candidate per span. Preserve rejected proposals privately. The original search can still retrieve those clauses.

The [Lean executable](../../../evidence/identity/FrameMain.lean) runs the [classifier](../../../evidence/identity/Frames.lean) on every span. A positive report needs a grounded participant and an allowed role. Nonquantitative reports need an action. The seven families cover starting, finishing, repairing, changing, acquiring, creating and attending. Unlisted actions retain the lemma. A recognized number with unit or a metric with a number routes to measurement checks. Require one recognized quantity plus separate nonoverlapping spans for subject, property, number and unit. Unrecognized numbers may pass as part of ordinary actions. Within each conversation the event key contains the lowercased participant, role, measurement flag, family or lowercased property, and literal unit. The value is deliberately omitted so a new reading can still be found.

[13 theorems](axioms.txt) establish admission conditions, exact span matching, class separation and key stability under changes to the value when the other fields remain eligible and equal. Lean rejects non-report **labels**. The host controls those labels, numeric detection, roles, scope, offsets, lemma and quantity count. A verb can be mislabeled as a property. A bound can be lost even though the quoted number is correct. No proof authenticates the input, proves the English interpretation, establishes real identity or covers hashing, graph storage, Python adapters or model answers. No candidate authorizes a state write.

## Graphs and comparison

At [NornicDB e50767a95](../ledger-query/methods.md) run two fresh [embedded stores](../../../evidence/chainprobe/main.go) per conversation. The host stores a SHA-256 digest of the key on the observation and builds NEXT_MENTION links. A second projection drops role, family, property and unit, retaining conversation and subject over exactly the same admitted mentions. It tests broad recall and may connect incompatible properties. [Load checks](../../../scripts/ledger-first/chain_ingest.py) verify graph counts and every returned neighbor against a Python reference. No scoring inputs enter the classifier. Earlier split assignments are consulted at traversal time. A direct hop between distinct groups within a tracked kind is excluded. Untracked origins remain possible.

[Retrieval](../../../scripts/ledger-first/frame_reader.py) unions immediate cross-report neighbors with the previous split-aware set, retaining the direct hits, disjoint same-report exclusion, quote order, ranking and prefix packing. All 400 prior character-limited evidence hashes and metrics matched. [Audit](../../../scripts/ledger-first/frame_audit.py) keeps the [previous eligibility rules](../ledger-chain/methods.md). Of 200 ordering cases, eight ambiguous and one missing case were excluded. Of 200 updates, ten unlabeled, nine overlapping and one ambiguous case were excluded. Of the remaining 180, 164 support the numeric diagnostic. A hit credits any clause from a cited report. Visibility of a reference number does not establish its meaning. Reach counts any cited report containing a shared key with an initial hit, ignoring depth, budget and vetoes. This is an optimistic diagnostic. It cannot measure correct event identification.

The primary subset excludes the first two conversations in each split. Use [paired bootstrap intervals](../../../scripts/ledger-first/summary_ledger.py) on group counts and paired grades, 10,000 draws of conversations within split with seed 20261217. Subjects and denominators are clustered. All cases have been studied before. The [sample review](review.csv) is an AI reading of isolated snippets without the question, grade or answer. It tests continuity of a specific subject or activity. Incomplete, ambiguous and inconsistent context limits interpretation. No review labels entered selection.

## Local trial

[Reader preparation](../../../scripts/ledger-first/frame_reader.py) reconstructed the 32 split prompts exactly, including direct positions. Apply both 16,000 characters and the [per-question hybrid prompt token cap](../ledger-clauses/mock.csv). Use the [same builds, model sources and decoding](../ledger-chain/methods.md) with the [fixed prompts](../../../scripts/ledger-first/reader.py). The original split calls came first historically. Alternate the two records per pair, reuse all 32 baseline requests and 11 identical event requests for each role, then run the remaining 21 per role locally. Recheck request identities, model filenames, builds and local Gemma weight digest. Qwen weights were not rehashed. No prompt contains an arm label. Temperature zero, seed 20261217, thinking disabled, possibly warm caches. [Results](../../../scripts/ledger-first/frame_results.py) require actual prompt usage to match template estimates, with identical stored results for repeated inputs. All 64 grades valid and all answers terminated normally. No paid calls.

The [post hoc audit](../../../scripts/ledger-first/frame_review.py) checks actual reader packets against source labels separately from the character-only audit. The three increased grades correspond to 500K-01 index 5, 1M-02 index 4 and 100K-02 index 11. Their cited hit counts stayed at 4, 7 and 1 respectively. Numeric visibility stayed at 1 on the update. Both answers cited 78% and emphasized a broader 85% as most recent. The added clauses were code fragments. The prior [hybrid run](../ledger-clauses/mock.csv) used different search and rendering. Its 15.5 points are context only. No reader ran on the participant-only arm.

## Reproduce

Use the [prior environments](../ledger-query/reproduce.md) and Lean 4.23.0 for Darwin arm64 with the [verified archive digest](../ledger-identity/methods.md). Set N to a NornicDB clone, P and E to the absolute evaluation and spaCy Python interpreters, B to BEAM, F to the release replay, C to the original chain workspace, I to the alias run and V to the provisional run. Set the prior local reader, judge and key-file variables. Use Bash at the Hug-Mun root. The compiled Lean binary requires leanc. Keep the system C compiler ahead of the Lean distribution for Go. The first Go test used Lean's bundled clang and could not find stddef.h. Retrying with system clang passed. The initial Python suite lacked prior Lean objects. Building those dependencies first resolved the failures. Raw inputs, model outputs and local logs stay private.

```bash
set -eu
umask 077
Q=$(mktemp -d)
R=$Q/report
D=$PWD/scripts/ledger-first
A=$PWD/evidence/chainprobe
export LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
mkdir "$LEAN_PATH" "$Q/source" "$R"
sh evidence/identity/check-provisional.sh
sh evidence/identity/check-frames.sh
cp "$LEAN_PATH/frames-axioms.txt" "$R/axioms.txt"
git -C "$N" archive e50767a95f96db85a4536309974d0d62d243c6d6 \
  go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$A"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/chain" "$A/main.go" "$A/timeline.go")
"$P" -m unittest discover -s "$D"
"$E" "$D/frame_controls.py" parse "$Q/controls.json"
"$P" "$D/frame_controls.py" run "$Q/controls.json" "$R"
"$P" "$D/event_frames.py" "$F" "$Q" event
"$P" "$D/event_frames.py" "$F" "$Q" participant
"$P" "$D/frame_audit.py" "$F" "$B" "$C" "$I" "$V" "$Q" "$R"
"$P" "$D/frame_reader.py" prepare "$Q" "$C" "$I" "$V" "$F"
"$P" "$D/frame_reader.py" reader "$Q" "$V" "$B"
"$P" "$D/frame_reader.py" judge "$Q" "$V" "$B"
"$P" "$D/frame_results.py" "$Q" "$C" "$I" "$V" "$R"
cp notes/ai-generated/event-frames/review.csv "$R/"
"$P" "$D/frame_review.py" "$Q" "$C" "$I" "$V" "$B" "$R"
```

The last command checks the saved inspection against the regenerated sample hashes. It cannot reproduce reviewer judgment.
