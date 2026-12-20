#!/bin/bash
# Offline recomputation from fresh report exports and recorded local model decisions.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-prewrite"
s=${SCRATCH_ROOT:?absolute private input directory}
base=${1:?report graph directory}
packets=${2:?selective opening}
repeat=${3:?repeated event directory}
cache=${4:?cached selections}
out=${5:?new directory}
phase=${6:-all}
case "$phase" in build|finish|extend|all) ;; *) exit 2 ;; esac
for dir in "$s" "$base" "$packets" "$repeat" "$cache" "$out"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
export LEAN_PATH="$out/build" GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd "$d"
if [[ "$phase" == build || "$phase" == all ]]; then
    mkdir "$out"
    mkdir "$out/build" "$out/police" "$out/context"
    python3 prewrite.py "$s" "$notes" "$base" "$out"
    python3 prewrite_reports.py build "$notes" "$base" "$repeat/windows" "$out/police"
    python3 prewrite_reports.py build "$notes" "$base" "$repeat/windows" "$out/context"
    for file in "$study"/{reader,routing,seal}.csv "$study"/{police,context}/{reader,seal}.csv; do
        cmp "$file" "$out/${file#"$study/"}"
    done
    echo "Prewrite graph replay passed"
fi
if [[ "$phase" == build ]]; then exit 0; fi
if [[ "$phase" == extend || "$phase" == all ]]; then
    python3 prewrite_extra.py "$s" "$notes" "$base" "$out"
    python3 prewrite_worlds.py "$notes" "$base" "$repeat/windows" "$out"
    python3 prewrite_score.py "$s" "$notes" "$base" "$packets" "$out/extra"
    python3 prewrite_extra.py "$s" "$notes" "$base" "$out" packing
    python3 prewrite_score.py "$s" "$notes" "$base" "$packets" "$out/packing"
fi
if [[ "$phase" == extend ]]; then exit 0; fi
for dir in answers police/answers context/answers judgments; do
    test -d "$cache/$dir"
    if [[ ! -e "$out/$dir" ]]; then ln -s "$cache/$dir" "$out/$dir"; fi
done
python3 prewrite_reader.py read offline "$notes" "$out"
python3 prewrite_reader.py grade offline "$s" "$notes" "$base" "$out"
python3 prewrite_reports.py score "$notes" "$out/police"
python3 prewrite_reports.py score "$notes" "$out/context"
python3 prewrite_score.py "$s" "$notes" "$base" "$packets" "$out"
python3 prewrite_alignment.py "$s" "$notes" "$out"
cd "$root/evidence/identity"
for family in SourceInventory Prewrite; do
    count=8
    lean -DwarningAsError=true -o "$LEAN_PATH/$family.olean" "$family.lean"
    lean -DwarningAsError=true "Check$family.lean" > "$LEAN_PATH/$family.txt"
    python3 check_proofs.py "$LEAN_PATH/$family.txt" "$family" "$family" "$count"
done
for phase in windows pages decoded; do
    lean --run PrewriteMain.lean "$phase" < "$out/$phase.jsonl"
done
lean --run PrewriteMain.lean extra < "$out/extra/decoded.jsonl"
lean --run PrewriteMain.lean extra < "$out/packing/decoded.jsonl"
for file in "$study"/*.csv "$study"/{police,context,extra,packing}/*.csv; do
    cmp "$file" "$out/${file#"$study/"}"
done
echo "Prewrite replay passed"
