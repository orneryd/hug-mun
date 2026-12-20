#!/bin/bash
# Reuse the private source-space inputs and the integrated build under find-prior.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch root}
lab2=${2:?find-prior}
dest=${3:?claim-paths}
lab4=${4:?event-budget}
lab5=${5:?assertion-links}
run8=${6:?source-space}
run9=${7:?fresh output directory}
for x in "$@";do [[ "$x" == /* ]];done
cd "$(dirname "$0")"
code="$PWD"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub9="$notes/action-index"
export PYTHONPATH="$code/../source-space:$code/../measure-paths:$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$run9" "$run9/graph"
ln -s "$run8/observations" "$run8/inventory.csv" "$run9/"
(cd ../../evidence
args=(-mod=readonly -modfile="$lab2/run.mod" -tags noui,nolocalllm)
files=(../scripts/find-prior/main.go ../scripts/find-prior/main_test.go)
go build "${args[@]}" -o "$run9/graph/probe" "${files[0]}"
go test "${args[@]}" -count=1 "${files[@]}"
go test "${args[@]}" -race -count=1 "${files[@]}"
go vet "${args[@]}" "${files[@]}")
(cd ../../evidence/identity
export LEAN_PATH="$run9"
lean -DwarningAsError=true -o "$run9/MeasurePaths.olean" MeasurePaths.lean
lean -DwarningAsError=true -o "$run9/ActionIndex.olean" ActionIndex.lean
lean -DwarningAsError=true CheckActionIndex.lean > "$run9/axioms.txt"
python3 check_proofs.py "$run9/axioms.txt" ActionIndex ActionIndex 6)
python3 -m unittest test_actions
(cd ../source-space && python3 -m unittest test_space)
(cd ../measure-paths && python3 -m unittest test_measures)
python3 action_bank.py "$s" "$notes" "$run9"
cmp "$run9/index.csv" "$pub9/index.csv"
mkdir "$run9/vehicles"
ln -s "$lab2/native" "$lab2/probe" "$run9/vehicles/"
bash ../statement-rank/replay.sh "$s" "$lab2" "$dest" "$run9/vehicles/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$run9/vehicles"
cmp "$notes/event-budget/police.csv" "$run9/vehicles/police.csv"
cmp "$notes/statement-rank/vehicles.csv" "$run9/vehicles/control/vehicles.csv"
echo verified
python3 fanout.py "$s" "$notes" "$lab5" "$run8" "$run9"
cmp "$run9/winners.csv" "$pub9/winners.csv"
python3 vehicle_actions.py "$s" "$notes" "$lab5" "$run9"
cp "$pub9/vehicle-seal.csv" "$run9/"
python3 choose.py "$s" "$notes" "$run8" "$run9"
cmp "$run9/seal.csv" "$pub9/seal.csv"
python3 grade_actions.py "$s" "$notes" "$lab4" "$run9"
python3 ceilings.py "$s" "$notes" "$run9"
python3 empty_paths.py "$s" "$notes" "$lab5" "$run9"
for name in ingestion search allocation bound paired-sets paired-order ordering-summary suite types numeric fragments value-deltas empty empty-beam rescued upper upper-detail vehicles;do
    cmp "$run9/$name.csv" "$pub9/$name.csv"
done
