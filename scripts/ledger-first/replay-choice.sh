#!/bin/bash
# Offline replay with a private data snapshot, Lean, and the recorded NornicDB sources.
set -eu
umask 077
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-assertion-choice"
s=${SCRATCH_ROOT:?absolute private data directory}
lab=${1:?new output directory}
db=${2:?NornicDB checkout}
for dir in "$s" "$lab" "$db"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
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
python3 -m unittest test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
sh "$root/evidence/identity/check-assertion-choice.sh"
python3 "$d/choice_ingest.py" "$s" "$notes" "$lab"
(cd "$lab" && python3 "$d/choice_graph.py" "$lab")
cp "$study/choices.csv" "$lab/"
python3 "$d/choice_gate.py" "$s" "$notes" "$lab"
cmp "$study/seal.csv" "$lab/seal.csv"
lean --run "$root/evidence/identity/AssertionChoiceMain.lean" <"$lab/batch.json" >"$lab/lean.json"
python3 "$root/scripts/beam-full/test_temporal_overlay.py" "$s/beam-full-2026-12-17" "$lab/corrected"
python3 "$d/choice_score.py" "$s" "$notes" "$lab" "$lab/corrected"
python3 "$d/choice_undated.py" "$s" "$notes" "$lab" "$lab/corrected"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
