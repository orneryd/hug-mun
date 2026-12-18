# AI-generated methods · Historical corrections and dependent answers

Codex · 18 December 2026 · Development data and synthetic tests · Independent review pending

[Protocol](protocol.md) and [controls](controls.json) frozen in cac73a5 · [Previous identity experiment](../temporal-referents/methods.md) 5a52b79 · [Assertion snapshots](../temporal-assertions/methods.md) 485f360 · [Retrieval, model settings and cache lineage](../temporal-independent/methods.md) 5ebd038 · [BEAM authors, versions, licenses and checksums](../beam-full/methods.md) · [Three local grading changes](../temporal-coverage/README.md) · [ANCS study and bibliography](ancs.md).

## Target and history

[Timeline.report and choose](../../../scripts/ledger-first/history_records.py) use a restricted grammar, explicit actor, action, owner, subject and conversation, plus a full calendar day. Earlier compatible records with an unknown day can veto a choice. Require one candidate before checking its current value against the stated old value. Preserve the original and the report order of accepted, stale and ambiguous edits. A successful edit links to the original and supersedes the previous version. This experiment changes values only. Event dates identify targets and cannot themselves be revised here.

Timeline.state selects the latest eligible effective day as of a report cutoff. Multiple records at that day yield no unique reading. The [controlled tests](../../../scripts/ledger-first/history_controls.py) compare the same recognizer with two history windows. The blended test uses 436 characters of planted evidence per history. No synthetic text enters native evaluation. [Repeated histories](../../../scripts/ledger-first/history_stress.py) and [typed ratings](../../../scripts/ledger-first/history_ratings.py) are exploratory diagnostics.

[Eight Lean results](../../../evidence/identity/HistoryGate.lean) cover missing and competing targets, key agreement, uniqueness, missing days, stale values, unrelated records and earlier readings. [Axiom report](history-gate.txt). Candidate extraction and timestamps are assumptions. The [executable comparison](../../../evidence/identity/HistoryGateMain.lean) checks Python decisions on supplied candidates. The [six dependency results](ancs.md) use a separate graph. Neither proof establishes the meaning of text. [Focused tests](../../../scripts/ledger-first/test_history_records.py) include changed endpoints and rejection cases.

## Native evaluation

[Import and selection](../../../scripts/ledger-first/history_trial.py) ingest 100 histories before consulting questions. The separate inventory diagnostic matched two of 12 candidate clauses by shape alone. It can mistake a prepositional phrase for a subject. No complete native report became a state. Keep the prior hybrid top 24 per side and split evidence. Of 200 questions, 166 produced two references each. The earlier rule accepted 28 endpoints and the later variants 29. Source counts test cited turn membership, a weaker condition than correct event identification. All variants were checked against the executable assertion rules.

[Audit](../../../scripts/ledger-first/history_audit.py) compares the baseline to the prior revisions arm and checks evidence, questions, answers and grade keys. Source checks use 195 mappings, excluding three ambiguous and two missing. Score all questions. A complete pair requires two source matches and a positive computed day count matching a single reference day quantity. Use local partial credit for broader answers. Both rubric versions use identical inputs. Paired 95% intervals resample conversations 10,000 times with seed 20261218. Identical predictions yield zero observed differences. There is no estimate of the effect on natural correction examples because none passed intake.

## Replay

Use a disposable checkout of this revision with the private inputs from the linked studies. The full data, weights and caches are excluded from Git. Use [Lean 4.23.0](https://github.com/leanprover/lean4/releases/tag/v4.23.0) on arm64 macOS, commit 50aaf682e9b74ab92880292a25c68baa1cc81c87, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, httpx 0.29.0 and snowballstemmer 3.2.1. Put Lean and the Python environment on PATH. Set LEDGER_JUDGE_PORT as in the previous run for cache identification. No live model is required.

```bash
set -eu
w=$PWD
d="$w/scripts/ledger-first"
n="$w/notes/ai-generated/temporal-history"
s="$w/scratch"
lab=$(mktemp -d)
p=$(command -v python3)
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH"
prior="$s/temporal-assertions-v1"
last="$s/temporal-referents-v1"
prev="$s/temporal-independent-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
o="$s/beam-temporal-v1"
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk history-gate recheck
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/history_controls.py" controls "$n"
"$p" "$d/history_controls.py" overlay "$f" "$prior" "$n"
"$p" "$d/history_stress.py" "$n"
"$p" "$d/history_trial.py" ingest "$f" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" run "$prior" "$prev" "$lab" "$n"
"$p" "$d/history_audit.py" "$lab" "$prev" "$last" "$b" "$o" "$n"
"$p" "$d/history_ratings.py" "$f" "$s/temporal-fields-v1" "$b" "$n"
"$p" "$d/history_cascade.py" "$n" "$lab"
(cd "$d" && "$p" -m unittest test_history_records test_referents test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

All 125 focused tests passed. A second run matched 113 SHA-256 checks across result CSVs, private decisions, cases, inventory and 100 registries. Ruff passed on the eight new Python files. No engine build or fresh inference was performed.
