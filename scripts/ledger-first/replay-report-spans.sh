#!/bin/bash
# Offline verification for the full-corpus report graph and answer comparison.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-event-spans"
s=${SCRATCH_ROOT:?absolute private data directory}
lab=${1:?new output directory}
db=${2:?NornicDB checkout}
for dir in "$s" "$lab" "$db"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=2 GOWORK=off
(
    cd "$root/evidence"
    git -C "$db" diff --quiet 0c3099b9378c886e12ce375a9bdc92cfdc366f1d -- pkg internal go.mod go.sum
    cp go.mod "$lab/run.mod"
    cp go.sum "$lab/run.sum"
    go mod edit -modfile="$lab/run.mod" -replace=github.com/orneryd/nornicdb="$db"
    go build -modfile="$lab/run.mod" -mod=mod -tags noui,nolocalllm -o "$lab/probe" ./ledgerprobe
)
cd "$lab"
python3 -m unittest test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/ReportSpans.olean" ReportSpans.lean
    lean -DwarningAsError=true CheckReportSpans.lean > "$LEAN_PATH/span.txt"
    python3 check_proofs.py "$LEAN_PATH/span.txt" ReportSpans ReportSpans 4
    sh check-assertion-choice.sh
)
python3 -u "$d/span_graph.py" "$s" "$notes" "$lab"
python3 -u "$d/span_read.py" "$s" "$notes" "$lab"
cmp "$study/extended.csv" "$lab/extended.csv"
python3 "$d/span_score.py" "$s" "$notes" "$lab"
python3 "$d/report_losses.py" "$s" "$notes" "$lab"
lean --run "$root/evidence/identity/ReportSpansMain.lean" < "$lab/check.jsonl"
python3 "$root/scripts/beam-full/test_temporal_overlay.py" "$s/beam-full-2026-12-17" "$lab/corrected"
for f in "$study"/*.csv; do
    case "${f##*/}" in
        seal.csv) continue ;; # Reconstructed and checked in span_read.
        reader.csv|answer-*.csv) continue ;; # Checked in replay-report-answers.
    esac
    cmp "$f" "$lab/${f##*/}"
done
echo "Source replay passed"
