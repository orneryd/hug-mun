#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch root}
prior=${2:?find-prior run}
claims=${3:?claim-paths run}
bridge=${4:?report-bridge run}
out=${5:?fresh output directory}
for x in "$@";do [[ "$x" == /* ]];done
cd "$(dirname "$0")"
code="$PWD"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/revision-groups"
export PYTHONPATH="$code/../report-bridge:$code/../action-index:$code/../source-space:$code/../measure-paths:$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$out" "$out/vehicles"
ln -s "$bridge/actions" "$bridge/observations" "$bridge/index.csv" "$bridge/inventory.csv" "$out/"
ln -s "$prior/native" "$prior/probe" "$out/vehicles/"
bash ../statement-rank/replay.sh "$s" "$prior" "$claims" "$out/vehicles/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$out/vehicles"
cmp "$notes/event-budget/police.csv" "$out/vehicles/police.csv"
cmp "$notes/statement-rank/vehicles.csv" "$out/vehicles/control/vehicles.csv"
ln -sfn "$bridge/graph/probe" "$out/vehicles/probe"
python3 ../report-bridge/dispatch.py "$s" "$notes" "$out"
cmp "$out/vehicle-seal.csv" "$notes/report-bridge/vehicle-seal.csv"
python3 partitions.py "$s" "$notes" "$out"
cmp "$out/revision-seal.csv" "$pub/revision-seal.csv"
export GROUP_RUN="$out"
args=(-tags noui,nolocalllm -mod=readonly -modfile="$prior/run.mod")
files=(../scripts/find-prior/repair/{main.go,main_test.go,queue_test.go,transaction_test.go,atomic_test.go,groups_test.go})
(cd ../../evidence
go vet "${args[@]}" "${files[@]}"
go test -count=1 "${args[@]}" -run '^TestProvisionalGroups$' "${files[@]}")
python3 check_history.py compare "$notes" "$out"
cmp "$out/history-seal.csv" "$pub/history-seal.csv"
python3 check_history.py grade "$notes" "$out"
python3 withdrawals.py "$s" "$notes" "$out"
python3 all_subsets.py "$s" "$notes" "$out"
(cd ../../evidence
for flag in '' '-race'; do
    go test $flag -v -count=1 "${args[@]}" -run '^Test(ProvisionalGroups|GroupConditions)$' "${files[@]}"
    cmp "$out/recovered.json" "$pub/recovered.json"
done)
for n in vehicles history selection dependencies withdrawals minimal subsets;do
    cmp "$out/$n.csv" "$pub/$n.csv"
done
bash ../find-prior/repair/replay-queue.sh "$prior" "$out/vehicles/advisory" > "$out/advisory.log"
(cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/RevisionGroups.olean" RevisionGroups.lean
lean -DwarningAsError=true CheckRevisionGroups.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" RevisionGroups RevisionGroups 8)
echo 'Membership replay matched.'
