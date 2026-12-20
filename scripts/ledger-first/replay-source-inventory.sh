#!/bin/bash
# Recreate both rubric audits. New model calls are disabled.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-source-inventory"
s=${SCRATCH_ROOT:?private data root}
base=${1:?rebuilt event spans}
packets=${2:?previous selective opening directory}
repeat=${3:?repeated event run}
cache=${4:?private cached inference}
out=${5:?new folder}
for dir in "$s" "$base" "$packets" "$repeat" "$cache" "$out"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
export LEAN_PATH="$out/build" GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir "$out"
mkdir "$LEAN_PATH"
for f in decisions answers judgments; do
    test -d "$cache/$f"
    ln -s "$cache/$f" "$out/$f"
done
python3 "$d/source_inventory.py" "$s" "$notes" "$base" "$packets" "$repeat/clean" "$out"
python3 "$d/inventory_more.py" "$s" "$notes" "$base" "$packets" "$repeat/axes" "$out"
python3 "$d/inventory_score.py" "$s" "$notes" "$base" "$packets" "$out"
python3 "$d/inventory_reports.py" build "$notes" "$base" "$repeat/windows" "$out"
python3 "$d/inventory_reports.py" score "$notes" "$out"
python3 "$d/inventory_reports.py" peak "$notes" "$base" "$repeat/windows" "$out"
python3 "$d/inventory_reports.py" score "$notes" "$out/assertions"
for file in "$study"/assertions/*.csv; do
    cmp "$file" "$out/assertions/${file##*/}"
done
python3 "$d/inventory_audit.py" prepare "$s" "$notes" "$out"
python3 "$d/inventory_audit.py" replay "$s" "$notes" "$out"
python3 "$d/inventory_gap.py" locations "$s" "$notes" "$base" "$packets" "$out"
python3 "$d/inventory_gap.py" join "$out"
python3 "$d/inventory_reader.py" replay-answers "$notes" "$out"
python3 "$d/inventory_reader.py" replay-grades "$s" "$base" "$notes" "$out"
cd "$root/evidence/identity"
lean -DwarningAsError=true -o "$LEAN_PATH/SourceInventory.olean" SourceInventory.lean
lean -DwarningAsError=true CheckSourceInventory.lean > "$LEAN_PATH/source.txt"
python3 check_proofs.py "$LEAN_PATH/source.txt" SourceInventory SourceInventory 8
lean --run SourceInventoryMain.lean links < "$out/links.jsonl"
lean --run SourceInventoryMain.lean links < "$out/assertions/links.jsonl"
lean --run SourceInventoryMain.lean < "$out/pages.jsonl"
for file in "$study"/*.csv; do
    case "${file##*/}" in review.csv) continue ;; esac
    cmp "$file" "$out/${file##*/}"
done
echo "Source inventory replay passed"
