#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch root}
prior=${2:?find-prior run}
claims=${3:?claim-paths run}
budget=${4:?event-budget run}
actions=${5:?action-index run}
out=${6:?new output directory}
for x in "$@";do [[ "$x" == /* ]];done
cd "$(dirname "$0")"
code="$PWD"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/report-bridge"
export PYTHONPATH="$code/../action-index:$code/../source-space:$code/../measure-paths:$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$out" "$out/graph" "$out/vehicles"
ln -s "$actions/actions" "$actions/observations" "$actions/index.csv" "$actions/inventory.csv" "$out/"
(cd ../../evidence
args=(-mod=readonly -modfile="$prior/run.mod" -tags noui,nolocalllm)
files=(../scripts/find-prior/main.go ../scripts/find-prior/main_test.go)
go build "${args[@]}" -o "$out/graph/probe" "${files[0]}"
go test "${args[@]}" -count=1 "${files[@]}"
go test "${args[@]}" -race -count=1 "${files[@]}"
go vet "${args[@]}" "${files[@]}")
python3 collect.py "$s" "$notes" "$actions" "$out"
cmp "$out/winners.csv" "$pub/winners.csv"
python3 deliver.py "$s" "$notes" "$actions" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
ln -s "$prior/native" "$prior/probe" "$out/vehicles/"
bash ../statement-rank/replay.sh "$s" "$prior" "$claims" "$out/vehicles/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$out/vehicles"
cmp "$notes/event-budget/police.csv" "$out/vehicles/police.csv"
cmp "$notes/statement-rank/vehicles.csv" "$out/vehicles/control/vehicles.csv"
ln -sfn "$out/graph/probe" "$out/vehicles/probe"
python3 dispatch.py "$s" "$notes" "$out"
cmp "$out/vehicle-seal.csv" "$pub/vehicle-seal.csv"
python3 histories.py generate "$s" "$notes" "$out"
cmp "$out/choices-seal.csv" "$pub/choices-seal.csv"
python3 histories.py audit "$notes" "$out"
python3 misses.py "$s" "$notes" "$out"
python3 score_bridge.py "$s" "$notes" "$budget" "$out"
for name in leads dispatch choices histories potential potential-detail allocation paired-order by-length search coverage suite numeric bound types ordering-summary contrasts;do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
python3 -m unittest test_bridge
(cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/ReportBridge.olean" ReportBridge.lean
lean -DwarningAsError=true CheckReportBridge.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" ReportBridge ReportBridge 8)
echo 'Report bridge replay matched.'
