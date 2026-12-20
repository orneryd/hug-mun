#!/bin/bash
# Private input snapshot plus three prior sealed offline replays.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-operation-router"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?completed recursive replay directory}
links=${2:?completed date-links replay directory}
instances=${3:?completed activity instance replay directory}
lab=${4:?new output directory}
for dir in "$s" "$prior" "$links" "$instances" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_operation_router test_activity_instance test_elapsed test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/OperationRouter.olean" OperationRouter.lean
    lean -DwarningAsError=true CheckOperationRouter.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" OperationRouter OperationRouter 13
)
python3 "$d/operation_router_pack.py" "$s" "$notes" "$prior" "$lab"
python3 "$d/operation_router_trial.py" "$s" "$notes" "$prior" "$links" "$instances" "$lab"
for part in more dense; do
    python3 "$d/operation_router_$part.py" "$s" "$notes" "$prior" "$lab"
done
{ cat "$lab/checks.json"; echo; cat "$lab/bounds.json"; echo; } | lean --run "$root/evidence/identity/OperationRouterMain.lean"
python3 "$d/operation_router_score.py" "$s" "$notes" "$prior" "$instances" "$lab"
python3 "$d/operation_router_extra_score.py" "$s" "$notes" "$prior" "$lab"
for f in "$study"/*.csv "$study"/*/*.csv; do
    cmp "$f" "$lab/${f#"$study"/}"
done
echo "Operation router replay passed"
