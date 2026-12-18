# AI-generated methods · Numeric meaning and referent

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 5319ac3 · [Operational choices](design.md) a45dcf6 · [Earlier study](../promotion/methods.md) 5c8ae62429f52b2febb714a2d0258b1827af3641 · [BEAM data, rights and splits](../beam-full/methods.md) · [Input hashes](../ledger-query/datasets.csv) · [Frozen hybrid lookup](../entity-first/methods.md)

## Ingestion

The [input builder](../../../scripts/ledger-first/semantic_infer.py) reads the same release inputs and verifies the [occurrence files](../entity-first/stores.csv) before applying the [previous extraction](../../../scripts/ledger-first/promotion.py). The 1,053 numeric candidates must have one matched metric and quantity, literal spans in a report-mode observation and a provisional participant. This selection inherits all previous extraction and identity errors. It excludes most conversation clauses. No question, answer key or scoring identifier is included in model input.

For each current observation, rank candidate keys by exact provisional key, participant token overlap, previous metric use, last turn and stable key. Consider keys sharing the provisional key, a participant word outside the noise list or a metric. Retain up to three histories with at most two reports each from earlier turns. Crop a long earlier clause to 120 leading and 60 trailing characters. The participant index and metric membership are updated per observation. Earlier clauses in the same turn can affect the shortlist, but their text is excluded from history. Qwen's output never changes which reports a later request will see. This controls for error propagation. The inherited keys may encode later context.

One direct, serial llama.cpp call per observation. The endpoint reported Qwen4-35B-A3B-GSQ-RCO-Q2_K_XL-00001-of-00002.gguf, build b13145-efa8709c5. The API alias differs from the file name. No independent weight hash. Temperature 0, seed 20261217, thinking disabled, maximum 16 tokens, grammar constrained to two characters. Each call proposes a meaning and one identity decision together. The two decisions share a prompt. Ablations change how we use the outputs, without isolating prompt interference. Local vote files bind the prompt and model via a digest and require a normal stop. Replays never refill a missing vote. The [synthetic controls](../../../scripts/ledger-first/semantic_controls.py) use a separate namespace. Only local tokenization and inference were requested. No paid or grading calls.

## Admission

[Raw and guarded decisions](claims.csv) contain digests rather than passages. [Host checks](../../../scripts/ledger-first/semantic_gate.py) require source anchoring and literal fields. The veto scans the entire clause for qualifiers. A limit on one number can therefore veto a valid exact claim about another. W and X collapse to unresolved for retrieval. E means a possible reported level. It grants no object identity, effective day or independent confirmation.

The host requires a matching distinctive phrase, two shared substantive tokens or a shared alphanumeric tag for the latest selected report. Disjoint tag sets, conflicting partitions for an identical phrase and listed separation words in the current participant veto links. Every selected history item must be anchored, in the same scope and earlier. Neither a menu match nor shared tokens establish physical identity.

[Lean Semantics](../../../evidence/identity/Semantics.lean) implements the guard. [Eleven theorems](semantics-axioms.txt) cover required inputs, rejection, bounded prior history and logical separation of meaning and identity given the supplied inputs. They do not prove the model, extraction or the host predicates. [Five additional checks](tiers-axioms.txt) concern a [separate access experiment](access.md).

## Graph and comparison

The [projector](../../../scripts/ledger-first/semantic_graph.py) uses the [question probe](../../../evidence/questionprobe/main.go) built against orneryd [NornicDB 164e2057](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5), accessed 17 December 2026. In each nonempty isolated store, an occurrence key has an ASSERTS edge to a claim carrying either its guarded role or a link to a later position. The [report query](../../../evidence/questionprobe/reports.cypher) reads these rows back and checks their order and content against the input. The application reconstructs a bidirectional one-hop view over these rows. [Projection digests](projections.csv) include empty scopes. No engine changes or new relationship target types.

The [reader](../../../scripts/ledger-first/semantic_read.py) keeps all existing candidates, the direct prefix of up to 96 positions, the frozen BGE-M3 hybrid entity hits and up to four report positions per hit. From direct or hybrid positions only, add the opposite endpoints of accepted links or all history proposals. Use at most one hop in either direction. Within equal question-token overlap, retain the previous ordering before new positions, with new ties broken chronologically. Where enabled, prioritize E within these ties. Render whole passages in report order without adding labels or changing the reader prompt.

Compare with layered on the same 400 questions and 16,000-character maximum. The [32 separate caps](capped.csv) use the previous per-question Qwen token limits, including prompt overhead. Original [source and number rules](../entity-first/methods.md) leave 191 ordering and 164 update questions eligible. The primary subset excludes conversations 1 and 2 per size. [Paired intervals](intervals.json) resample conversations within size 10,000 times with seed 20261217. The corpus and prior failures were already known. Multiple exploratory comparisons are unadjusted. See [changes](coverage-changes.csv) and [capped changes](capped-changes.csv) relative to layered. Missing rows are unchanged.

The [audit](../../../scripts/ledger-first/semantic_audit.py) replays every scope with a numeric candidate, checks rendered hashes, and counts positions and actual appearances. [Exposure](exposure.csv) simulates one touch per distinct evaluation prompt containing a passage, including direct positions. Four prompts per conversation is a poor proxy for production demand. These are neither observed access events nor inputs to ranking.

## Review

The [32 smallest digests](review.csv) were [selected](../../../scripts/ledger-first/semantic_sample.py) without reading votes. Codex interpreted them before scoring, with prior exposure to some passages. The prompt, rule code, sample decisions and controls were committed in fe6ce56 before inspecting predictions. A positive identity label selects one best-supported earlier history. A dash accepts any decline. A repeated report can establish a reference for this review without being an independent source. The balanced control crosses eight meanings with two explicit identities and an ambiguous third prompt using the same two earlier messages. These correlated cases are not a population estimate. No independent adjudication. The [earlier counterexamples](previous-pairs.csv) are a post hoc replay of [29 previously reviewed pairs](../promotion/review.csv), with no claim of blindness.

## Post hoc audit

After scoring, [trace the missed numbers](../../../scripts/ledger-first/semantic_misses.py) across [all eligible updates](updates.csv), including successes as a check. Use the original [value visibility diagnostic](../../../scripts/ledger-first/clause_support.py) on the same cited user turns. Each column records whether the pool contains every required numeric literal. A literal can belong to another claim. A missing literal can be inferable from other values. This audit cannot establish answerability.

Compare original user turns, all parsed clauses before ranking, [participant-bearing occurrence records](../entity-first/methods.md), the full quoted text of the classified subset, their extracted values and just guarded exact values. Compare the actual packet with all pre-budget candidates and with the packet plus every occurrence or every classified observation. These unlimited unions deliberately ignore the context ceiling to diagnose omissions. No reference data flows back into the reader. Verify packet hashes before comparing. The initial audit checked the 18 misses only. The expanded audit includes all 164 eligible updates.

## Reproduction

Use Bash from Hug-Mun with Python 3.12, Go 1.27.4, Lean 4.23.0 and the [previous environment and private input paths](../promotion/methods.md#reproduction). F must be the ledger-first release directory. Set R to the completed promotion workspace with prior links intact. Configure LEDGER_READER_PORT and LEDGER_READER_KEY_FILE for the pinned local reader through a private tunnel. Keep Q private. Inference precedes controls here. The sample labels are frozen, so a replication can reuse them without reviewing predictions.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
H=$PWD/evidence/questionprobe
AP=$PWD/evidence/accessprobe
Q=$(mktemp -d)
Y=$Q/results
mkdir "$Y" "$Q/build" "$Q/source"
ln -s "$R" "$Q/previous"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2 PYTHONPATH="$D"
for unit in provisional frames occurrence dual context relations clocks roles entity resolution questions promotion semantics tiers; do
 sh "evidence/identity/check-$unit.sh"
done
cp "$Q/build/"{semantics,tiers}-axioms.txt "$Y/"
REV=164e2057b8ca4a3f3b9f1d22ad592ac0366278e5
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/ask" "$H/main.go"
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/access" "$AP/main.go"
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$AP"/*.go
 go test -tags noui,nolocalllm -mod=readonly -count=1 -race "$AP"/*.go
 go vet -tags noui,nolocalllm -mod=readonly "$AP"/*.go)
"$P" -m unittest discover -s "$D"
"$P" "$D/semantic_access.py" "$Q" "$Y"
"$P" "$D/semantic_sample.py" "$Q" "$F" "$V"
cp notes/ai-generated/semantics/review.csv "$Y/"
"$P" "$D/semantic_infer.py" "$Q" "$F" "$V"
"$P" "$D/semantic_controls.py" "$Q" "$Y"
"$P" "$D/semantic_graph.py" "$Q" "$F" "$V" "$Y"
args=("$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O")
"$P" "$D/semantic_read.py" prepare "${args[@]}"
for mode in coverage capped; do
 "$P" "$D/semantic_read.py" "$mode" "${args[@]}" "$B" "$Y"
done
"$P" "$D/semantic_audit.py" reach "${args[@]}" "$Y"
"$P" "$D/semantic_audit.py" summarize "$Q" "$Y"
"$P" "$D/semantic_retrospective.py" "$Q" "$F" "$V" "$Y"
"$P" "$D/semantic_misses.py" "${args[@]}" "$B" "$Y"
```

The [Go evidence module checks](../../../evidence/README.md#try-the-example) run separately against its own pinned dependency. The release-specific access probe also passed ordinary tests, race tests and vet with 72.9% statement coverage on the ordinary run. macOS reported duplicate objc linker warnings. A test fixture initially supplied the wrong argument count. After correction, 75 Python tests passed.
