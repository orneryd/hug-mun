#!/bin/bash
# Requires the private offline replay of the recursive windows, no live models.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-date-links"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?absolute path to completed recursive replay}
lab=${2:?new output directory}
for dir in "$s" "$prior" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/DateLinks.olean" DateLinks.lean
    lean -DwarningAsError=true CheckDateLinks.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" DateLinks DateLinks 12
)
for part in graph trial score; do
    python3 "$d/date_links_$part.py" "$s" "$notes" "$prior" "$lab"
done
for part in predict score; do
    python3 "$d/date_links_joint.py" "$part" "$s" "$notes" "$prior" "$lab"
done
python3 "$d/date_links_alternatives.py" "$s" "$notes" "$prior" "$lab"
{
    cat "$lab/checks.json" "$lab/joint/joint.json"
    echo
    cat "$lab/retained.json"
} | lean --run "$root/evidence/identity/DateLinksMain.lean"
for f in "$study"/*.csv "$study"/joint/*.csv; do
    cmp "$f" "$lab/${f#"$study"/}"
done
echo "Date link replay passed"
