#!/bin/bash
# Offline, using the existing replay-report-spans, recursive and timeline axes outputs.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_KEY OPENAI_API_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-selective-open"
s=${SCRATCH_ROOT:?private input snapshot}
base=${1:?completed report graph replay}
prior=${2:?completed recursive reports replay}
axes=${3:?completed timeline axes replay}
out=${4:?new directory}
for dir in "$s" "$base" "$prior" "$axes" "$out";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$out"
mkdir "$out/build"
export PYTHONPATH="$d" LEAN_PATH="$out/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$out"
python3 -m unittest test_selective_open test_joint_assignment test_timeline_axes
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/SelectiveOpen.olean" SelectiveOpen.lean
    lean -DwarningAsError=true CheckSelectiveOpen.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" SelectiveOpen SelectiveOpen 4
)
python3 "$d/selective_open.py" "$s" "$notes" "$base" "$prior" "$axes" "$out"
python3 "$d/selective_open_graph.py" "$notes" "$base" "$out"
lean --run "$root/evidence/identity/SelectiveOpenMain.lean" < "$out/checks.jsonl"
python3 "$d/selective_open_pick.py" "$notes" "$base" "$axes" "$out"
python3 "$d/selective_open_score.py" "$s" "$notes" "$base" "$out"
for f in "$study"/*.csv;do
    cmp "$f" "$out/${f##*/}"
done
echo "Selective reopening replay passed"
