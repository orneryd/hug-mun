#!/bin/bash
# Use a completed replay-recursive-reports.sh workspace. No inference server.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-event-year"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?absolute path to completed recursive replay}
lab=${2:?new output directory}
for dir in "$s" "$prior" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=2
cd "$lab"
python3 -m unittest test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/EventYear.olean" EventYear.lean
    lean -DwarningAsError=true CheckEventYear.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" EventYear EventYear 8
)
python3 "$d/event_year_trial.py" "$s" "$notes" "$prior" "$lab"
cmp "$study/seal.csv" "$lab/seal.csv"
lean --run "$root/evidence/identity/EventYearMain.lean" < "$lab/checks.json"
python3 "$d/event_year_score.py" "$s" "$notes" "$prior" "$lab"
python3 "$d/event_year_pairs.py" "$s" "$notes" "$prior" "$lab/pairs"
cmp "$study/pairs/pair-seal.csv" "$lab/pairs/pair-seal.csv"
python3 "$d/event_year_audit.py" "$s" "$notes" "$prior" "$lab"
for f in "$study"/*.csv "$study"/pairs/*.csv; do
    cmp "$f" "$lab/${f#"$study"/}"
done
echo "Event year replay passed"
