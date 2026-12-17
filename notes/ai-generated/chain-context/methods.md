# AI-generated methods · Giving Qwen the earlier chain

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 808e24a · [Synthetic histories](earlier.csv) 3258066 · [Previous study](../dual/methods.md) 6d6c845 · [BEAM source, version and rights](../beam-full/methods.md) · [Input hashes](../ledger-query/datasets.csv)

## Treatment

The earlier offline shortlist fixes 699 of 5,938 adjacent user-clause pairs across 100 BEAM conversations. A clause can be a fragment. Neither these pairs nor the BEAM conversations are unseen. Eligibility for the shortlist can depend on later candidates. The narrow causal claim concerns only which earlier reports enter each request.

[Replay](../../../scripts/ledger-first/contextual.py) processes source positions in recording order, scoped to one conversation. It uses the [previously extracted occurrence flags](../occurrence/methods.md) and [participant phrases](../../../scripts/ledger-first/event_frames.py). Match the lowercased phrase for clause A. Use B only if A lacks a phrase. For matching reported occurrences keep the last observation per earlier turn and at most three distinct turns, oldest first, up to 360 characters each. A repeated phrase is a candidate match. Different objects can share it. Even later clauses of the current turn cannot see that turn as history. No prediction becomes an input to another pair.

The [request builder](../../../scripts/ledger-first/dual_infer.py) gives Qwen a single current pair and either an empty list or earlier quotes. Both sides use identical instructions. Alternate request order by pair index. Reuse one response when no earlier quotes exist. Use direct llama.cpp on Radeon with Qwen4 35B A3B GSQ RCO Q2_K_XL, build b13145-efa8709c5, seed 20261217, temperature 0, thinking disabled, 16-token cap and one constrained letter. Check model filename and build on each request. We did not rehash remote weights. Server caches can be warm. No T3, Bifrost, DeepSeek, Luna, answer generation, Gemma grading or paid calls. Differences from the prior batch comparison also include prompt wording and JSON shape.

[Original labels](../dual/fixtures.csv) use G goal, S success, F failure, P partial, Z unchanged, C causal effect and N abstention. Earlier synthetic reports are supplied by the test. They do not test automatic entity lookup. The previous fixtures supply intent and separation for admission. The one-label format cannot represent every simultaneous effect.

## What was proved

[Lean 4.23.0](../ledger-identity/methods.md) checks [ten new theorems](axioms.txt) over [a formal selector and admission policy](../../../evidence/identity/Context.lean). Given newest-first source actions, a selection has bounded length, strictly decreasing turn numbers, matching nonempty scope and topic, a nonempty source ID and a reported occurrence. The first eligible turn is maximal for a sorted input. Prepending later actions does not affect the result. A vote cannot borrow a cue absent from the current pair. Any list of suggestions leaves the occurrence log intact. Posting a fresh, sourced event without authority extends the log and preserves every state read.

The [compiled selector](../../../evidence/identity/ContextMain.lean) independently scans candidate lists that include current and future turns. [Validation](../../../scripts/ledger-first/context_check.py) compares the selected identifiers to the online replay, checks source slices and reconstructs the paired request hashes. The model never receives the validation lists. The Python host supplies order, anchor choice, text, topic, intent, occurrence, identity conflicts and lexical support. The proof does not establish those inputs, authorship, real-world time, true identity, model judgment or equivalence of all host code. The earlier identity separation veto is applied after inference and can use later information. A fully online identity resolver remains untested.

## What was measured

The [graph runner](../../../scripts/ledger-first/context_graph.py) rebuilds two sets of independent embedded NornicDB graphs on fetched [release/v1.5.6 revision bb81ec8](https://github.com/orneryd/NornicDB/tree/bb81ec87a917a5160d7d723b345139645a974df4). It uses the previous schema. The approved occurrence and discussion routes stay fixed. Only provisional links differ. The BEAM graph has no model-authorized state writes. Hug-Mun reconstructs the chain from source observations during replay. The database neither prompts Qwen nor supplies a live read during the model call.

[Selection](../../../scripts/ledger-first/context_read.py) uses 96 frozen positions, direct matches first, one-hop expansion and unchanged ranking, 16,000 characters and whole quotes. The _history suffix adds the earlier-action retrieval rule independently of the ingestion treatment. Both versions of each comparison use the same downstream lookup. Labels enter the [offline audit](../../../scripts/ledger-first/context_audit.py) after selection. It repeats the five archived comparison arms across 400 questions. Eligibility follows the [previous study](../dual/methods.md). Resample conversations within split, paired, 10,000 draws with seed 20261217. Identical packets imply identical retrieval input. Citation coverage measures turn presence and numeric visibility checks required numbers. Neither measures correct answers.

Separately, reproduce the previous individual token caps on the original 32 local questions using the same model tokenizer and chat template. Only evidence is compared. Grade changes cannot be inferred. Spot-check at most 24 raw disagreements by lowest pair ID digest. Codex sees earlier reports and the current pair without either vote or the reference answer. Record uncertain readings separately. This selected sample lacks independent human review and cannot estimate population accuracy.

## Reproduction

Use Bash from Hug-Mun, the [previous pinned tools and input directories](../dual/methods.md) and the same protected local server settings. U is the previous dual workspace. Keep restricted text, credentials and model logs private. Use a fresh Q to avoid reusing graphs. The sequential commands below can also run graph construction in stream mode while requests finish, as done in this run.

```bash
set -eu
umask 077
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
Q=$(mktemp -d)
R=$Q/report
mkdir "$R" "$Q/source" "$Q/build"
cp notes/ai-generated/chain-context/earlier.csv "$R/"
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
for test in provisional frames occurrence dual context; do sh "evidence/identity/check-$test.sh"; done
REV=bb81ec87a917a5160d7d723b345139645a974df4
git -C "$N" archive "$REV" go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/dualprobe" "$G/main.go" "$G/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/contextual.py" "$Q" "$F" "$O" "$U"
for arm in alone context; do
 "$P" "$D/context_graph.py" "$arm" offline "$Q" "$F" "$O" "$U"
done
"$P" "$D/context_check.py" "$Q" "$F" "$O" "$U" "$R"
"$P" "$D/context_controls.py" controls "$Q" "$R"
"$P" "$D/context_controls.py" capped "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O"
for mode in coverage capped; do
 "$P" "$D/context_audit.py" "$mode" "$Q" "$F" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$R"
done
# Inspect Q/blind.json privately and supply R/review.csv in digest order.
"$P" "$D/context_results.py" "$R"
```

## Verification notes

The release probe passed its focused Go tests with 90.4% statement coverage. The 49 Python tests include a mock server, exhaustive occurrence flags on a six-turn example, repeated same-turn mentions, a later report, mismatched scopes, selection when the first subject is missing, and clipping by Unicode character. The initial Lean draft did not reduce the zero-length case by reflexivity. Simplification with the selector equations fixed that proof. [Dependency checks](../../../evidence/identity/check_proofs.py) covered 17 previous and ten new theorems. The old 24 control outputs and request hashes covering all 699 previous pairs reproduced after refactoring. No NornicDB product code changed.
