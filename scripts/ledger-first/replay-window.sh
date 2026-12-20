#!/bin/bash
# Private BEAM snapshots, activity cache, fitted dials and installed tools required.
set -eu
umask 077
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
s=${SCRATCH_ROOT:?absolute private data directory}
lab=${1:?new absolute output directory}
db=${2:?NornicDB checkout}
cache=${3:?activity-action directory with vectors and output}
plugin=${4:?completed dials run}
for dir in "$lab" "$db" "$s" "$cache" "$plugin"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE PAPER_EMBED_URL
export PYTHONPATH="$d" LEAN_PATH="$lab/build" NORNICDB_VECTOR_CPU_BRUTE_MAX_N=100000
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=2 GOWORK=off
mkdir "$lab"
mkdir "$lab/build"
(
    cd "$root/evidence/identity"
    for base in ParallelSearch EventPrecision OriginIntersection ReportChoice; do
        lean -DwarningAsError=true -o "$LEAN_PATH/$base.olean" "$base.lean"
    done
)
(
    cd "$lab"
    GIT_CEILING_DIRECTORIES="$(dirname "$lab")" git apply --no-index "$d/native-attention.patch"
    cd "$db"
    git diff --quiet 0c3099b9378c886e12ce375a9bdc92cfdc366f1d -- pkg internal go.mod go.sum
    go build -mod=readonly -tags noui,nolocalllm -o "$lab/native" "$lab/experiments/evidence/attention/main.go"
)
python3 -m unittest test_window_budget test_dial_rank test_dial_contrast
python3 "$d/window_pack.py" "$s" "$notes" "$lab"
python3 "$d/window_controls.py" "$s" "$notes" "$cache" "$lab"
python3 -u "$d/window_trial.py" "$s" "$notes" "$cache" "$plugin" "$lab"
python3 "$d/window_select.py" "$s" "$notes" "$lab"
python3 "$d/window_joint.py" "$s" "$notes" "$lab"
python3 "$root/scripts/beam-full/test_temporal_overlay.py" "$s/beam-full-2026-12-17" "$lab/corrected"
python3 "$d/window_score.py" "$s" "$notes" "$lab"
python3 "$d/window_joint_score.py" "$s" "$notes" "$lab" "$lab/corrected"
for f in "$notes/temporal-attention-window/results/"*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Reproduced all window results."
