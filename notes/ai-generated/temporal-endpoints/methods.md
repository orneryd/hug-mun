# AI-generated methods · Database-checked temporal answers

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 65e0c28 · [Control](../temporal-milestones/methods.md) 59e6c20 · [BEAM authors, dataset and input hashes](../beam-full/methods.md) · [Correction v1](../temporal-coverage/README.md)

## Three decisions

1. [Ingest](../../../scripts/ledger-first/epoch_ingest.py) the first matched day/week phrase and first supported full date in a user report. The parser normalizes a number and unit. Qwen classifies direct start, immediate handoff, plan, relative time or unresolved. Use direct llama.cpp Qwen4 35B A3B GSQ RCO Q2_K_XL, build b13145-efa8709c5, one excerpt at a time, grammar SHPRU, temperature zero, seed 20261217, four output tokens maximum, thinking disabled. Check filename and build, remote weights not rehashed. The [prior methods](../temporal-ingest/methods.md) give the model lineage and local judge hash. No questions, scoring IDs or labels in ingestion. Require additional narrow wording and subject checks. A nonmatch means unsupported by this parser. English phrases, multiple dates, quoted examples, colloquial units, negation and other subjects can defeat these heuristics.
2. [Select endpoint candidates](../../../scripts/ledger-first/epoch_trial.py) from the prior visible milestone hints. Handle day/week questions with between or after syntax. Use shared terms weighted two for at least seven characters and one otherwise after simple normalization. The highest and second scores, date role eligibility, report turn and scope go to the database. Unrecognized prompts have empty proposals. [NornicDB Cypher](../../../evidence/epoch/epoch_test.go) checks positive distinct report turns within scope, ordered civil days, eligible roles, a minimum score of two and strict separation from the runner-up. Compute elapsed days by subtraction. This is a structural gate. A high score can identify the wrong event. Same-turn ranges, ties between repeated reports and other question forms lose coverage.
3. Add the computed candidate and turn IDs or a warning for unresolved routed queries to the frozen evidence. To fit the same 16,000-character maximum, shorten a long unprotected excerpt only if necessary, retaining all headers. Reuse the original evidence if the addition cannot fit. Reader instructions and models are unchanged. Prompt wording and clipping can affect answers independently of arithmetic. The reader can disregard the warning. The [prior graph](../temporal-ingest/methods.md) supplies hybrid rankings, access promotion and snapshot traversal unchanged. The interval and endpoint Cypher ran fresh on isolated in-memory Badger graphs using [orneryd/NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a), Go 1.27.4, darwin/arm64. The queries run on proposed records. The engine does not resolve language or discover all possible endpoints.

## Verification

[EpochGate](../../../evidence/identity/EpochGate.lean) and [Bridge](../../../evidence/identity/Bridge.lean) check [14](epoch-axioms.txt) and [five](bridge-axioms.txt) theorem dependencies using [Lean 4.23.0](../ledger-identity/methods.md). These cover duration arithmetic, half-open intervals, typed admissibility, chronology, same-subject handoff and projection separation. Every database decision was compared with the executable model, including abstentions. Agreement on this finite input set is not a proof of equivalence. No theorem establishes extraction quality, factuality or correctness of the database implementation.

The [post hoc extension](extension.md) uses [adjacent reports](../../../scripts/ledger-first/epoch_bridge.py) and [Cypher edges](../../../evidence/epoch/bridge_test.go). The controlled handoff syntax requires a matching named project, explicit phase completion and immediate transition. It is deliberately narrow and unsuitable as general entity resolution. The prior report supplies an end candidate only. A POSSIBLE_HANDOFF edge and a positive gate are required before writing the inferred interval with PRECEDES. A temporal.epoch constraint groups phases by conversation, subject and axis. The primary single-turn trial isolates candidates by turn instead of merging histories. A separate Projection label holds schedule windows. The two typed positive controls manually supply H to isolate database logic. They receive no benchmark credit.

[Score](../../../scripts/ledger-first/temporal_evaluate.py) 200 packets with five invalid source mappings excluded from group coverage. Grade 22 questions from 11 conversations with local Gemma, original and corrected v1 rubrics using each saved answer twice. Three rubrics differ. Reuse identical reader and judge calls by hash. Paired bootstrap resamples whole conversations 10,000 times with seed 20261217. [Direct checks](../../../scripts/ledger-first/epoch_audit.py) compare the numeric output to the single integer day count in each applicable rubric after retrieval and check the two source groups against the original transcripts. This selective diagnostic is separate from mock grades. All data have been seen before. No official evaluator or paid API.

## Reproduction

Use absolute paths and the private workspace conventions of the [previous study](../temporal-milestones/methods.md), with prior set to its completed run, src to the NornicDB checkout, w to Hug-Mun and lab to a fresh directory. Keep local service aliases identical for cache checks. The commands use the same previously authorized local reader and judge, without a hosted fallback. Start from the Hug-Mun root.

```sh
set -eu
export PYTHONPATH="$d" LEAN_PATH="$lab/build" GOMAXPROCS=2 GOWORK=off
mkdir -p "$lab/build" "$lab/release"
git -C "$src" archive d2c1d0fabacc225e675ef08205d50e20d62b0e0a | tar xf - -C "$lab/release"
cp evidence/go.mod "$lab/check.mod"
cp evidence/go.sum "$lab/check.sum"
(cd evidence && go mod edit -modfile="$lab/check.mod" -replace=github.com/orneryd/nornicdb="$lab/release")
export GOFLAGS="-mod=readonly -modfile=$lab/check.mod -tags=noui,nolocalllm -p=2"
sh evidence/identity/check-milestone.sh
sh evidence/identity/check-epoch.sh
"$p" -m unittest test_epoch test_temporal_trial test_milestone
"$p" "$d/epoch_ingest.py" "$f" "$lab"
"$p" "$d/epoch_trial.py" prepare "$prior" "$lab"
export HUG_EPOCH="$lab"
(cd evidence && go test -count=1 ./epoch)
"$p" "$d/epoch_trial.py" render "$prior" "$lab"
cp -R "$prior/answers" "$prior/grades" "$lab/"
for action in read coverage grade compare
do
  "$p" "$d/temporal_evaluate.py" "$action" "$lab" "$b" "$h" "$o" milestones epoch
done
"$p" "$d/epoch_audit.py" direct "$lab" "$b" "$o"
"$p" "$d/epoch_audit.py" paired "$lab" "$prior" "$b" "$o"
"$p" "$d/epoch_bridge.py" prepare "$f" "$lab"
export HUG_BRIDGE="$lab"
(cd evidence && go test -count=1 ./epoch && go test -race -count=1 ./epoch)
"$p" "$d/epoch_bridge.py" audit "$lab"
"$p" "$d/epoch_overlap.py" run "$lab"
(cd evidence && HUG_EPOCH="$lab/overlap" HUG_BRIDGE="$lab/overlap" go test -race -count=1 ./epoch)
"$p" "$d/epoch_overlap.py" audit "$lab"
```

Verification used the full Hug-Mun evidence module with go test -count=1 ./..., go vet ./... and go test -race -count=1 ./... under those build flags. The private bridge test was separately exercised with both inputs enabled. All 13 packages passed. The linker warned about duplicate -lobjc flags. The initial Python run lacked the previous Milestone module. Rebuilding that prerequisite and rerunning passed all 14 tests. Replaying cached classifiers and the final Cypher code reproduced both proposal files, primary decisions and packets byte for byte. The [overlap replay](../../../scripts/ledger-first/epoch_overlap.py) compares changed outcomes separately. No product code, public release, full NornicDB suite or new embedding pass. Logs, raw responses and source excerpts stay private.
