#!/bin/bash
# Reuse the inputs of measure-paths and an absolute empty output path.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch root}
lab2=${2:?find-prior}
dest=${3:?claim-paths}
lab4=${4:?event-budget}
lab5=${5:?assertion-links}
lab6=${6:?missing-fields root}
run7=${7:?measure-paths including the verified graph}
run8=${8:?fresh output directory}
for x in "$@";do [[ "$x" == /* ]];done
cd "$(dirname "$0")"
code="$PWD"
root=$(cd ../.. && pwd)
notes="$root/notes/ai-generated"
pub7="$notes/measure-paths"
pub8="$notes/source-space"
export PYTHONPATH="$code/../measure-paths:$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$run8" "$run8/graph"
ln -s "$run7/observations" "$run7/inventory.csv" "$run8/"
(cd ../../evidence && go build -mod=readonly -modfile="$lab2/run.mod" -tags noui,nolocalllm -o "$run8/graph/probe" ../scripts/find-prior/main.go)
python3 -m unittest test_space
(cd ../measure-paths && python3 -m unittest test_measures)
(cd ../../evidence/identity
export LEAN_PATH="$run8"
lean -DwarningAsError=true -o "$run8/MeasurePaths.olean" MeasurePaths.lean
lean -DwarningAsError=true -o "$run8/SourceSpace.olean" SourceSpace.lean
lean -DwarningAsError=true CheckSourceSpace.lean > "$run8/axioms.txt"
python3 check_proofs.py "$run8/axioms.txt" SourceSpace SourceSpace 5)
out="$run8/vehicles";mkdir "$out" "$out/graph" "$out/anchor"
ln -s "$lab2/native" "$lab2/probe" "$run8/inventory.csv" "$run8/observations" "$out/"
for n in graph anchor;do ln -s "$run8/graph/probe" "$out/$n/probe";ln -s ../police.csv "$out/$n/police.csv";done
bash ../statement-rank/replay.sh "$s" "$lab2" "$dest" "$out/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$out"
cmp "$notes/event-budget/police.csv" "$out/police.csv"
python3 ../measure-paths/vehicle_measures.py "$s" "$notes" "$lab5" "$out"
python3 ../measure-paths/vehicle_measures.py "$s" "$notes" "$lab5" "$out" anchor
cmp "$pub7/fragments.csv" "$out/fragments.csv"
cmp "$pub7/vehicles.csv" "$out/graph/vehicles.csv"
echo verified
python3 freeze.py "$s" "$notes" "$lab5" "$lab6/source" "$run8"
cmp "$run8/graph/hops.csv" "$run7/verified/graph/hops.csv"
(cd "$run8" && shasum -a 256 -c "$pub8/search.sha256")
out="$run8/space"
mkdir "$out"
ln -s "$run8/observations" "$run8/inventory.csv" "$out/"
python3 fit.py "$s" "$notes" "$run8" "$out"
cmp "$run8/vehicle-space.csv" "$pub8/vehicle-space.csv"
cmp "$out/seal.csv" "$pub8/seal.csv"
python3 score_space.py "$s" "$notes" "$lab4" "$out"
for n in allocation bound paired-sets numeric ordering-summary suite types usage value-deltas;do
    cmp "$out/$n.csv" "$pub8/$n.csv"
done
mkdir "$run8/extra" "$run8/extra/graph"
(cd ../../evidence
args=(-mod=readonly -modfile="$lab2/run.mod" -tags noui,nolocalllm)
files=(../scripts/find-prior/main.go ../scripts/find-prior/main_test.go)
go build "${args[@]}" -o "$run8/extra/graph/probe" "${files[0]}"
go test "${args[@]}" -count=1 "${files[@]}"
go test "${args[@]}" -race -count=1 "${files[@]}"
go vet "${args[@]}" "${files[@]}")
ln -s "$run8/observations" "$run8/inventory.csv" "$run8/extra/"
python3 more_links.py "$s" "$notes" "$lab5" "$run8"
cmp "$run8/extra/seal.csv" "$pub8/extra/seal.csv"
python3 score_space.py "$s" "$notes" "$lab4" "$run8/extra"
for n in allocation bound paired-sets numeric ordering-summary suite types usage value-deltas fragments;do
    cmp "$run8/extra/$n.csv" "$pub8/extra/$n.csv"
done
python3 trace_space.py "$s" "$notes" "$lab5" "$run8"
cmp "$out/residuals.csv" "$pub8/residuals.csv"
cmp "$run8/extra/failures.csv" "$pub8/extra/failures.csv"
python3 paired_audit.py "$run8"
cmp "$run8/subgroups.csv" "$pub8/subgroups.csv"
cmp "$run8/endpoints.csv" "$pub8/endpoints.csv"
if [[ -n "${9:-}" ]]; then
    c++ -std=c++17 -Wall -Wextra -O2 count_tokens.cpp $(pkg-config --cflags --libs llama ggml) -o "$run8/tokenizer"
    python3 token_cost.py "$s" "$notes" "$run8" "$9"
    cmp "$run8/token-cost.csv" "$pub8/token-cost.csv"
fi
