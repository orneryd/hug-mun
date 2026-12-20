#!/bin/bash
# Rebuild with saved private inputs and decisions. No inference or grading API.
set -eu
umask 077
unset OPENAI_API_KEY OPENAI_KEY ALLOW_LUNA PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-single-event"
s=${SCRATCH_ROOT:?private data root}
base=${1:?report graph directory}
packets=${2:?selective opening}
repeat=${3:?repeated event directory}
cache=${4:?cached selections}
out=${5:?new replay directory}
for dir in "$s" "$base" "$packets" "$repeat" "$cache" "$out"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$out"
mkdir "$out/build"
export LEAN_PATH="$out/build" GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
test -d "$cache/answers"
ln -s "$cache/answers" "$out/answers"
cd "$d"
python3 single_event.py ingest "$notes" "$base" "$out"
python3 single_event.py prepare "$notes" "$base" "$repeat/axes" "$repeat/windows" "$out"
python3 single_event.py offline "$notes" "$out"
python3 single_graph.py "$notes" "$base" "$out"
cd "$root/evidence/identity"
for family in SingleEvent TimelineAxes; do
    count=6
    if [[ "$family" == TimelineAxes ]]; then count=9; fi
    lean -DwarningAsError=true -o "$LEAN_PATH/$family.olean" "$family.lean"
    lean -DwarningAsError=true "Check$family.lean" > "$LEAN_PATH/$family.txt"
    python3 check_proofs.py "$LEAN_PATH/$family.txt" "$family" "$family" "$count"
done
lean --run SingleEventMain.lean < "$out/decisions.jsonl"
lean --run SingleEventMain.lean order < "$out/permutations.jsonl"
python3 "$d/single_score.py" "$s" "$notes" "$base" "$packets" "$repeat/axes" "$out"
python3 "$d/single_first.py" "$s" "$base" "$packets" "$out"
for file in "$study"/*.csv; do
    cmp "$file" "$out/${file#"$study/"}"
done
echo "Single event replay passed"
