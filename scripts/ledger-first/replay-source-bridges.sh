#!/bin/bash
# Offline from frozen conversations and model decisions. Use a fresh output directory.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-source-bridges"
s=${SCRATCH_ROOT:?private data root}
base=${1:?event spans}
packets=${2:?selective opening}
repeat=${3:?repeated event directory}
prev=${4:?prior action search}
cache=${5:?cached decisions}
out=${6:?new directory}
for dir in "$s" "$base" "$packets" "$repeat" "$prev" "$cache" "$out"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$out"
mkdir "$out/build"
export LEAN_PATH="$out/build" GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for f in answers judgments; do
    test -d "$cache/$f"
    ln -s "$cache/$f" "$out/$f"
done
cd "$d"
python3 -c 'import sys;from pathlib import Path;from bridge_graph import smoke;smoke(*map(Path,sys.argv[1:]))' "$base/probe" "$out/smoke.log"
python3 bridge_reader.py prepare pair "$s" "$notes" "$base" "$prev" "$out"
ln -s "$out/answers" "$out/pair/answers"
python3 bridge_reader.py offline pair "$notes" "$out"
python3 source_bridges.py "$s" "$notes" "$base" "$prev" "$repeat/axes" "$base/probe" "$out"
python3 bridge_score.py build "$notes" "$base" "$repeat/windows" "$out"
python3 bridge_score.py score "$s" "$notes" "$base" "$packets" "$out"
python3 bridge_reader.py prepare source "$s" "$notes" "$base" "$out" "$out"
ln -s "$out/answers" "$out/source/answers"
python3 bridge_reader.py offline source "$notes" "$out"
python3 bridge_judge.py offline "$s" "$notes" "$base" "$out"
python3 bridge_diagnostic.py "$s" "$notes" "$base" "$packets" "$prev" "$out"
cd "$root/evidence/identity"
for family in SourceInventory ActionDials SourceBridges; do
    count=8
    if [[ "$family" != SourceInventory ]]; then count=5; fi
    lean -DwarningAsError=true -o "$LEAN_PATH/$family.olean" "$family.lean"
    lean -DwarningAsError=true "Check$family.lean" > "$LEAN_PATH/$family.txt"
    python3 check_proofs.py "$LEAN_PATH/$family.txt" "$family" "$family" "$count"
done
for f in witness checks; do
    lean --run SourceBridgesMain.lean < "$out/$f.jsonl"
done
lean --run ActionDialsMain.lean < "$out/rotation.jsonl"
lean --run SourceInventoryMain.lean < "$out/pages.jsonl"
for f in links union; do
    lean --run SourceInventoryMain.lean links < "$out/$f.jsonl"
done
for file in "$study"/*.csv "$study"/{graph,pair,source}/*.csv; do
    cmp "$file" "$out/${file#"$study/"}"
done
echo "Source bridge replay passed"
