#!/bin/bash
# Rebuild from a completed replay-report-spans.sh workspace. No model requests.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-event-requery"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?absolute path to completed report span replay}
lab=${2:?new output directory}
for dir in "$s" "$prior" "$lab"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=2
cd "$lab"
cp "$prior/probe" "$lab/probe"
python3 -m unittest test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    for name in ReportSpans RecursiveReports; do
        lean -DwarningAsError=true -o "$LEAN_PATH/$name.olean" "$name.lean"
        lean -DwarningAsError=true "Check$name.lean" > "$LEAN_PATH/$name.txt"
    done
    python3 check_proofs.py "$LEAN_PATH/ReportSpans.txt" ReportSpans ReportSpans 4
    python3 check_proofs.py "$LEAN_PATH/RecursiveReports.txt" RecursiveReports RecursiveReports 7
    sh check-assertion-choice.sh
)
python3 -u "$d/recursive_reports.py" "$s" "$notes" "$prior" "$lab"
cmp "$study/extended.csv" "$lab/extended.csv"
python3 "$d/recursive_trial.py" source "$s" "$notes" "$lab"
python3 "$d/recursive_losses.py" "$s" "$notes" "$lab"
lean --run "$root/evidence/identity/ReportSpansMain.lean" <"$lab/check.jsonl"
python3 "$root/scripts/beam-full/test_temporal_overlay.py" "$s/beam-full-2026-12-17" "$lab/corrected"
python3 "$d/recursive_fragments.py" predict "$notes" "$lab"
cmp "$study/fragments.csv" "$lab/fragments.csv"
python3 "$d/recursive_fragments.py" score "$notes" "$lab"
cp "$study/reader.csv" "$lab/"
python3 "$d/recursive_trial.py" seal "$s" "$notes" "$lab"
cmp "$study/answer-seal.csv" "$lab/answer-seal.csv"
lean --run "$root/evidence/identity/AssertionChoiceMain.lean" <"$lab/batch.json" >"$lab/lean.json"
python3 "$d/recursive_trial.py" score "$s" "$notes" "$lab"
python3 "$d/recursive_reconcile.py" inputs "$s" "$lab" >"$lab/combined.jsonl"
lean --run "$root/evidence/identity/RecursiveReportsMain.lean" <"$lab/combined.jsonl" >"$lab/combined.json"
python3 "$d/recursive_reconcile.py" score "$s" "$lab"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Recursive replay passed"
