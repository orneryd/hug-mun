#!/bin/bash
# Offline from frozen conversations and model decisions. Use a fresh output directory.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-action-dials"
s=${SCRATCH_ROOT:?private data root}
base=${1:?event spans}
packets=${2:?selective opening}
repeat=${3:?repeated event directory}
inv=${4:?prior source inventory}
cache=${5:?cached decisions}
out=${6:?new directory}
for dir in "$s" "$base" "$packets" "$repeat" "$inv" "$cache" "$out"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$out"
mkdir "$out/build"
export LEAN_PATH="$out/build" GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for f in answers judgments; do
    test -d "$cache/$f"
    ln -s "$cache/$f" "$out/$f"
done
python3 "$d/action_dials.py" "$s" "$notes" "$base" "$inv" "$repeat/axes" "$out"
python3 "$d/action_score.py" build "$notes" "$base" "$repeat/windows" "$out"
python3 "$d/action_score.py" score "$s" "$notes" "$base" "$packets" "$out"
python3 "$d/action_reach.py" "$s" "$notes" "$base" "$packets" "$repeat/axes" "$out"
python3 "$d/action_spread.py" "$s" "$notes" "$base" "$repeat/axes" "$repeat/windows" "$out"
python3 "$d/action_score.py" bands "$s" "$notes" "$base" "$packets" "$out"
cd "$root/evidence/identity"
for family in SourceInventory ActionDials; do
    count=8
    if [[ "$family" == ActionDials ]]; then count=5; fi
    lean -DwarningAsError=true -o "$LEAN_PATH/$family.olean" "$family.lean"
    lean -DwarningAsError=true "Check$family.lean" > "$LEAN_PATH/$family.txt"
    python3 check_proofs.py "$LEAN_PATH/$family.txt" "$family" "$family" "$count"
done
for dir in "$out" "$out/bands"; do
    lean --run ActionDialsMain.lean < "$dir/rotation.jsonl"
    lean --run SourceInventoryMain.lean < "$dir/pages.jsonl"
    for f in links union; do
        lean --run SourceInventoryMain.lean links < "$dir/$f.jsonl"
    done
done
cd "$d"
python3 - "$s" "$base" "$notes" "$out" <<'PY'
import sys
from pathlib import Path
from action_dials import STUDY
from inventory_reader import answer, grade

s,base,notes,out=map(Path,sys.argv[1:])
answer(notes,out,True,STUDY,16)
grade(s,base,notes,out,True,STUDY)
PY
for file in "$study"/*.csv "$study"/graph/*.csv "$study"/bands/*.csv "$study"/bands/graph/*.csv; do
    cmp "$file" "$out/${file#"$study/"}"
done
echo "Action search replay passed"
