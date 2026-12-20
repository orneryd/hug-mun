#!/bin/bash
# All evaluators use historical or recorded responses. No inference endpoints.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_KEY OPENAI_API_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-joint-assignment"
s=${SCRATCH_ROOT:?private input snapshot}
base=${1:?completed report graph replay}
windows=${2:?completed action windows replay}
axes=${3:?completed timeline axes replay}
lines=${4:?completed line evidence replay}
pairs=${5:?completed pair alignment replay}
out=${6:?new directory}
for dir in "$s" "$base" "$windows" "$axes" "$lines" "$pairs" "$out";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$out"
mkdir "$out/build"
export PYTHONPATH="$d" LEAN_PATH="$out/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$out"
python3 -m unittest test_joint_assignment test_pair_alignment test_line_evidence test_timeline_axes test_action_windows
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/JointAssignment.olean" JointAssignment.lean
    lean -DwarningAsError=true CheckJointAssignment.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" JointAssignment JointAssignment 4
)
for f in "$notes/temporal-pair-alignment"/*.csv;do
    cmp "$f" "$pairs/${f##*/}"
done
python3 "$d/joint_assignment_graph.py" "$notes" "$base" "$windows" "$axes" "$out"
lean --run "$root/evidence/identity/JointAssignmentMain.lean" 468 < "$out/evidence.jsonl"
python3 "$d/joint_assignment_pack.py" "$base" "$axes" "$out"
python3 "$d/joint_assignment_fragment.py" "$notes" "$base" "$axes" "$out"
python3 "$d/joint_assignment_score.py" "$s" "$notes" "$base" "$axes" "$lines" "$out"
python3 "$d/joint_assignment_citations.py" "$s" "$notes" "$base" "$axes" "$out"
python3 "$d/joint_assignment_judge.py" "$s" "$notes" "$pairs" "$out"
lean --run "$root/evidence/identity/JointAssignmentMain.lean" "$(wc -l < "$out/matching.jsonl" | tr -d ' ')" < "$out/matching.jsonl"
for f in "$study"/*.csv;do
    cmp "$f" "$out/${f##*/}"
done
echo "Joint assignment replay passed"
