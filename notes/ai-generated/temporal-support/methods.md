# AI-generated methods · Source independence after a revision

Codex · 18 December 2026 · Exposed development data and synthetic interventions · Independent review pending

[Protocol](protocol.md) 73d7d02 · [Baseline](../temporal-history/methods.md) and [ANCS study and citation](../temporal-history/ancs.md) 9f3a1db · [Assertion snapshots](../temporal-assertions/methods.md) 485f360 · [Reader, judge, retrieval and cache lineage](../temporal-independent/methods.md) 5ebd038 · [BEAM authors, data versions, licenses and hashes](../beam-full/methods.md) · [Local corrected-v1](../temporal-coverage/README.md).

## Contract

For a single scoped claim, the input contains a cached value, superseded versions with original sources and alternative paths to possible values. Each path requires all its leaves. Paths must already be flattened to their original evidence, with the relevant scope, effective time, completeness flag and origin labels supplied. Versions and origins are separate identifiers. All required versions must be present and current. An argument can independently preserve an answer only if the source labels on both sides are known and no required origin is among those changed. The argument may reuse an unaffected premise. Contrary current evidence vetoes reuse even when its origin is uncertain. If both the old and another value have live paths, flag conflict. If only alternatives survive, require recomputation. No replacement is automatically endorsed.

[Lean specification](../../../evidence/identity/Support.lean) · [Executable checker](../../../evidence/identity/SupportMain.lean) · [Axiom inventory](support.txt) · [Python policy](../../../scripts/ledger-first/support_paths.py)

Eight theorems establish the necessary and sufficient reuse condition, preservation with a qualifying witness, veto by live dissent, path completeness, known and separate origins, rejection of superseded leaves, exclusion of shared origins as independent witnesses and invariance to duplicating an existing path. The proof accepts the supplied evidence model. It cannot establish the facts, actual independence, correct extraction, arithmetic or equivalence to the Python application.

[Controls](../../../scripts/ledger-first/support_controls.py) use the previous Timeline importer for a duration change, stale attempt and reversal. Python recomputes the dates. The other support paths and targeted withdrawal conditions are supplied. The [grid](grid.csv) tests three changed sets against every ordered pair from 32 path variants, combining two conclusion values, eight premise lists and two readiness flags. All 3,072 Python classifications matched Lean. Further cross-checks covered 17 examples, 30 native claims, 204 simulations, 36 repeat-policy decisions and 102 provenance faults. These are correlated tests. The [regression suite](../../../scripts/ledger-first/test_support_paths.py) also checks claim scope, lost premises, stale sources, budget overflow and audit identifiers.

## Evaluation

The [trial](../../../scripts/ledger-first/support_trial.py) reruns the prior importer, query parser and top 24 hybrid ranks per endpoint. Index hashes, baseline decisions and inventories must agree. The history arm retained 1,303 of 1,330 dated assertions after identity filtering in 100 conversations. We searched for repeat candidates using actor, action, object, date, position, method and normalized source text within a conversation. All user reports in a conversation share a conservative source label. This is a stress assumption. The importer cannot establish the original observer from the speaker alone.

166 of 200 questions parsed. The actual source quotes and any identity witnesses had to appear at their indicated turns in the original packet. All 29 accepted endpoints were visible. The one direct day calculation uses both endpoints. The other answers lack machine-readable derivation traces. No accepted correction was available. We checked that the baseline predictions and evidence were unchanged before reusing both sets of cached grades with the [existing audit](../../../scripts/ledger-first/history_audit.py). This is a conditional replay. No model was called. A changed answer requires fresh grading. Three ambiguous and two missing citation mappings affect only source checks. Paired 95% intervals resample conversations 10,000 times with seed 20261218. Identical predictions force the observed differences to zero.

The synthetic trials use 34 claim and source combinations from 30 distinct source IDs. Each withdrawal has six conditions. The controlled input includes original quotes, an opaque endpoint value or day count, and structured alternative paths. The largest serialized case used 1,666 characters. These smaller diagnostic packets test logic only. The native packets were unchanged and reached 16,000 characters. The [later diagnostic](repeats-plan.md) and [implementation](../../../scripts/ledger-first/support_repeats.py) change source attribution without modifying the evidence. The deliberate faults keep the expected decisions fixed.

An initial CSV used the same field name for the withdrawn ID and the version policy. A failing regression reproduced the omission. The new withdrawn column restored the ID. Comparison of the remaining columns showed no changed decisions or packet digests.

## Replay

Use a disposable Hug-Mun checkout with the prior private inputs, snapshots, packets and grade caches from the linked studies. No raw transcripts or credentials are included. Use arm64 macOS, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, httpx 0.29.0, snowballstemmer 3.2.1 and [Lean 4.23.0](https://github.com/leanprover/lean4/releases/tag/v4.23.0) commit 50aaf682e9b74ab92880292a25c68baa1cc81c87. Put both tools on PATH. Set LEDGER_JUDGE_PORT as in the baseline for cache identification.

```bash
set -eu
w=$PWD
d="$w/scripts/ledger-first"
n="$w/notes/ai-generated/temporal-support"
s="$w/scratch"
lab=$(mktemp -d)
p=$(command -v python3)
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH"
prior="$s/temporal-assertions-v1"
last="$s/temporal-referents-v1"
hist="$s/temporal-history-v1"
prev="$s/temporal-independent-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
o="$s/beam-temporal-v1"
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk history-gate recheck support
do
  sh "evidence/identity/check-$x.sh"
done
"$p" "$d/support_controls.py" "$n" "$lab"
"$p" "$d/history_trial.py" ingest "$f" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" run "$prior" "$prev" "$lab" "$n"
cmp "$lab/decisions.csv" "$hist/decisions.csv"
cmp "$lab/inventory.csv" "$hist/inventory.csv"
"$p" "$d/support_trial.py" trial "$prior" "$prev" "$lab" "$n"
"$p" "$d/support_trial.py" grade "$lab" "$prev" "$last" "$b" "$o" "$n"
"$p" "$d/support_repeats.py" "$prior" "$lab" "$n"
(cd "$d" && "$p" -m unittest test_support_paths test_history_records test_referents test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial)
```

The replay matched 117 SHA-256 checks over all result CSVs, the proof inventory, private cases, decisions, inventory and 100 registries. All 132 focused tests passed. Ruff passed on the five new Python files. No database or manuscript changes.
