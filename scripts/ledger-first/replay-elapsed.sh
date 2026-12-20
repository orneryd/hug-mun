#!/bin/bash
# Private input snapshot plus two prior sealed offline replays.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-elapsed"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?completed recursive replay directory}
links=${2:?completed date-links replay directory}
lab=${3:?new output directory}
for dir in "$s" "$prior" "$links" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_elapsed test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    for name in EventYear Elapsed; do
        lean -DwarningAsError=true -o "$LEAN_PATH/$name.olean" "$name.lean"
        lean -DwarningAsError=true "Check$name.lean" > "$LEAN_PATH/$name.txt"
    done
    python3 check_proofs.py "$LEAN_PATH/EventYear.txt" EventYear EventYear 8
    python3 check_proofs.py "$LEAN_PATH/Elapsed.txt" Elapsed Elapsed 10
)
for part in trial anchor cross; do
    python3 "$d/elapsed_$part.py" "$s" "$notes" "$prior" "$links" "$lab"
done
cat "$lab/checks.jsonl" "$lab/anchor/checks.jsonl" "$lab/cross/checks.json" | lean --run "$root/evidence/identity/ElapsedMain.lean"
python3 "$d/elapsed_metadata.py" "$s" "$notes" "$lab"
for part in score cross_score; do
    python3 "$d/elapsed_$part.py" "$s" "$notes" "$prior" "$links" "$lab"
done
for f in "$study"/*.csv "$study"/*/*.csv; do
    cmp "$f" "$lab/${f#"$study"/}"
done
echo "Elapsed-time replay passed"
