#!/bin/bash
# Rebuild request bodies. Only cached local model responses are permitted here.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-layout-reader"
s=${SCRATCH_ROOT:?private data root}
base=${1:?replayed event-spans directory}
packets=${2:?selective open packets}
repeat=${3:?repeated event run with clean, axes and windows}
cache=${4:?private responses}
out=${5:?new output directory}
for dir in "$s" "$base" "$packets" "$repeat" "$cache" "$out"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
export LEAN_PATH="$out/build" GOMAXPROCS=1
mkdir "$out"
mkdir "$LEAN_PATH"
for f in answers judgments selections; do
    test -d "$cache/$f"
    ln -s "$cache/$f" "$out/$f"
done
python3 "$d/layout_reader.py" "$s" "$notes" "$base" "$packets" "$repeat/clean" "$out"
python3 "$d/layout_select.py" prepare "$s" "$notes" "$base" "$repeat/axes" "$repeat/clean" "$out"
python3 "$d/layout_select.py" replay "$notes" "$out"
python3 "$d/layout_judge.py" replay "$s" "$notes" "$base" "$out"
python3 "$d/layout_audit.py" summary "$notes" "$out"
python3 "$d/layout_audit.py" audit "$s" "$notes" "$base" "$packets" "$repeat/clean" "$out"
python3 "$d/layout_reports.py" graph "$notes" "$base" "$repeat/windows" "$out"
python3 "$d/layout_parent.py" "$s" "$notes" "$base" "$repeat/axes" "$repeat/clean" "$out"
python3 "$d/layout_parent_score.py" "$s" "$notes" "$base" "$packets" "$out"
python3 "$d/layout_reports.py" score "$notes" "$out"
python3 "$d/layout_audit.py" checks "$out"
cd "$root/evidence/identity"
lean -DwarningAsError=true -o "$LEAN_PATH/IsolatedPick.olean" IsolatedPick.lean
lean -DwarningAsError=true CheckIsolatedPick.lean > "$LEAN_PATH/isolated.txt"
python3 check_proofs.py "$LEAN_PATH/isolated.txt" IsolatedPick IsolatedPick 9
lean --run IsolatedPickMain.lean < "$out/checks.jsonl"
for file in "$study"/*.csv; do
    cmp "$file" "$out/${file##*/}"
done
echo "Local reader replay passed"
