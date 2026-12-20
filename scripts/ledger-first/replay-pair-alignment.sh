#!/bin/bash
# One offline replay. All original text and weights stay outside Git.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-pair-alignment"
s=${SCRATCH_ROOT:?private input snapshot}
base=${1:?completed report graph replay}
windows=${2:?completed action windows replay}
lines=${3:?completed line evidence replay}
out=${4:?new directory}
for dir in "$s" "$base" "$windows" "$lines" "$out";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$out"
mkdir "$out/build"
export PYTHONPATH="$d" LEAN_PATH="$out/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$out"
python3 -m unittest test_pair_alignment test_line_evidence test_timeline_axes test_action_windows
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/PairAlignment.olean" PairAlignment.lean
    lean -DwarningAsError=true CheckPairAlignment.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" PairAlignment PairAlignment 9
)
for f in "$notes/temporal-line-evidence"/*.csv;do
    cmp "$f" "$lines/${f##*/}"
done
python3 "$d/pair_alignment_reports.py" predict "$notes" "$base" "$windows" "$lines" "$out"
python3 "$d/pair_alignment_reports.py" score "$notes" "$out"
python3 "$d/pair_alignment_graph.py" "$notes" "$base" "$windows" "$out"
python3 "$d/pair_alignment_placebo.py" build "$notes" "$lines" "$out"
python3 "$d/pair_alignment_score.py" "$s" "$notes" "$lines" "$out"
cat "$out/consensus.jsonl" "$out/greedy.jsonl" | lean --run "$root/evidence/identity/PairAlignmentMain.lean"
for f in "$study"/*.csv;do
    cmp "$f" "$out/${f##*/}"
done
echo "Pair alignment replay passed"
