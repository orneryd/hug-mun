#!/bin/bash
# Requires the same private inputs and both experimental NornicDB changes.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=${1:?scratch root}
old=${2:?find-prior run with integrated run.mod}
previous=${3:?claim-paths run}
base=${4:?event-budget run}
prior=${5:?assertion-links run}
last=${6:?missing-fields source subdirectory}
out=${7:?fresh absolute output}
for x in "$@";do [[ "$x" == /* ]];done
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/measure-paths"
export PYTHONPATH="$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$out" "$out/graph" "$out/anchor" "$out/combo"
ln -s "$old/native" "$out/native"
ln -s "$old/probe" "$out/probe"
ln -s ../police.csv "$out/graph/police.csv"
ln -s ../police.csv "$out/anchor/police.csv"
ln -s ../observations "$out/combo/observations"
cd "$root/evidence"
args=(-mod=readonly -modfile="$old/run.mod" -tags noui,nolocalllm)
files=(../scripts/find-prior/main.go ../scripts/find-prior/main_test.go)
go test "${args[@]}" -count=1 "${files[@]}"
go test "${args[@]}" -race -count=1 "${files[@]}"
go vet "${args[@]}" "${files[@]}"
go build "${args[@]}" -o "$out/graph/probe" "${files[0]}"
ln -s ../graph/probe "$out/anchor/probe"
cd identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/MeasurePaths.olean" MeasurePaths.lean
lean -DwarningAsError=true CheckMeasurePaths.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" MeasurePaths MeasurePaths 8
cd "$code"
python3 -m unittest test_measures
(cd ../missing-fields && python3 -m unittest test_fields test_links_local)
python3 measured_spans.py "$s" "$notes" "$out"
for n in inventory ingestion;do cmp "$pub/$n.csv" "$out/$n.csv";done
bash ../statement-rank/replay.sh "$s" "$old" "$previous" "$out/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$out"
cmp "$notes/event-budget/police.csv" "$out/police.csv"
python3 vehicle_measures.py "$s" "$notes" "$prior" "$out"
python3 vehicle_measures.py "$s" "$notes" "$prior" "$out" anchor
cmp "$pub/fragments.csv" "$out/fragments.csv"
cmp "$pub/vehicles.csv" "$out/graph/vehicles.csv"
python3 activity.py "$s" "$notes" "$prior" "$last" "$out"
cmp "$pub/seal.csv" "$out/seal.csv"
python3 check_paths.py "$s" "$notes" "$prior" "$last" "$out"
python3 combine.py "$s" "$notes" "$prior" "$out"
for mode in . combo;do
    cmp "$pub/$mode/seal.csv" "$out/$mode/seal.csv"
    python3 grade_measures.py "$s" "$notes" "$base" "$out/$mode"
    for n in bound contrasts numeric ordering-summary suite types usage changed;do
        cmp "$pub/$mode/$n.csv" "$out/$mode/$n.csv"
    done
done
python3 residuals.py "$s" "$notes" "$prior" "$out" >"$out/private.txt"
cmp "$pub/residuals.csv" "$out/residuals.csv"
python3 hops.py "$out"
cmp "$pub/hops.csv" "$out/hops.csv"
