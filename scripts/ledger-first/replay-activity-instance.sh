#!/bin/bash
# Private input snapshot plus three prior sealed offline replays.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-activity-instance"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?completed recursive replay directory}
links=${2:?completed date-links replay directory}
worlds=${3:?completed elapsed replay directory}
lab=${4:?new output directory}
for dir in "$s" "$prior" "$links" "$worlds" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_activity_instance test_elapsed test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/ActivityInstance.olean" ActivityInstance.lean
    lean -DwarningAsError=true CheckActivityInstance.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" ActivityInstance ActivityInstance 10
)
python3 "$d/activity_instance_trial.py" "$s" "$notes" "$prior" "$links" "$worlds" "$lab"
lean --run "$root/evidence/identity/ActivityInstanceMain.lean" <"$lab/checks.json"
python3 "$d/activity_instance_alternatives.py" "$s" "$notes" "$prior" "$links" "$lab"
python3 "$d/activity_instance_score.py" "$s" "$notes" "$prior" "$worlds" "$lab"
python3 "$d/activity_instance_missing.py" "$s" "$prior" "$lab"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Activity instance replay passed"
