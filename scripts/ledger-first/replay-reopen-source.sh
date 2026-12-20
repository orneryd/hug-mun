#!/bin/bash
# Private input snapshot plus three prior sealed offline replays.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-reopen-source"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?completed recursive replay directory}
links=${2:?completed date-links replay directory}
router=${3:?completed operation router replay directory}
lab=${4:?new output directory}
for dir in "$s" "$prior" "$links" "$router" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_reopen_source test_operation_router test_activity_instance test_elapsed test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/OperationRouter.olean" OperationRouter.lean
    lean -DwarningAsError=true -o "$LEAN_PATH/ReopenSource.olean" ReopenSource.lean
    lean -DwarningAsError=true CheckReopenSource.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" ReopenSource ReopenSource 8
)
python3 "$d/reopen_source_graph.py" "$s" "$notes" "$prior" "$router" "$lab"
python3 "$d/reopen_source_police.py" "$notes" "$prior" "$links" "$router" "$lab"
python3 "$d/reopen_source_reader.py" replay "$s" "$notes" "$prior" "$lab"
{
    for f in addresses fiction/addresses bounds choices; do
        cat "$lab/$f.json"
        echo
    done
} | lean --run "$root/evidence/identity/ReopenSourceMain.lean"
python3 "$d/reopen_source_allocate.py" "$s" "$notes" "$prior" "$lab"
python3 "$d/reopen_source_score.py" "$s" "$notes" "$prior" "$router" "$lab"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Reopened source replay passed"
