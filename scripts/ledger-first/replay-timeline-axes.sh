#!/bin/bash
# Private input snapshot plus four prior sealed offline replays.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-timeline-axes"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?completed recursive replay directory}
base=${2:?completed report graph replay directory}
router=${3:?completed operation router replay directory}
windows=${4:?completed action windows directory}
lab=${5:?new output directory}
for dir in "$s" "$prior" "$base" "$router" "$windows" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_timeline_axes test_action_windows test_reopen_source test_operation_router test_activity_instance test_elapsed test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/TimelineAxes.olean" TimelineAxes.lean
    lean -DwarningAsError=true CheckTimelineAxes.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" TimelineAxes TimelineAxes 9
)
python3 "$d/timeline_axes.py" "$s" "$notes" "$base" "$lab"
python3 "$d/timeline_axes_search.py" "$prior" "$lab"
python3 "$d/timeline_axes_clarify.py" "$notes" "$windows" "$lab"
python3 "$d/timeline_axes_graph.py" run "$notes" "$base" "$lab"
python3 "$d/timeline_axes_graph.py" seal "$lab"
cat "$lab/checks.jsonl" "$lab/clarify.jsonl" | lean --run "$root/evidence/identity/TimelineAxesMain.lean"
python3 "$d/timeline_axes_retry.py" prepare "$base" "$lab"
python3 "$d/timeline_axes_retry.py" apply "$notes" "$base" "$lab"
cat "$lab/retry/checks.jsonl" "$lab/clarify.jsonl" | lean --run "$root/evidence/identity/TimelineAxesMain.lean"
python3 "$d/timeline_axes_score.py" "$s" "$notes" "$prior" "$router" "$windows" "$lab"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Timeline axes replay passed"
