#!/bin/bash
# Private offline replay. Inputs and output must be absolute paths.
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 GOMAXPROCS=3 GOWORK=off
s=${1:?private scratch root}
repo=${2:?NornicDB integration checkout}
model=${3:?local Qwen3 0.6B file}
out=${4:?new output directory}
for path in "$@"; do [[ "$path" = /* ]]; done
[[ $(git -C "$repo" rev-parse HEAD) = 20ec61109e62acbb2e14e174da54bc726de4d973 ]]
git -C "$repo" diff HEAD --quiet
source "$(dirname "$0")/paths.sh"
code=$PWD
mkdir "$out" "$out/input"
cd ../../evidence
cp go.mod "$out/run.mod"
cp go.sum "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$repo" \
   -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
go build -mod=mod -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/graph" "$code/graph.go"
go test -count=1 -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm "$code"/graph{,_test}.go
cd "$code"
python3 prepare_stream.py "$s" "$out/input" > "$out/prep"
python3 review.py "$out" "$model" > "$out/graph.log"
python3 police.py "$notes" "$out" "$model"
python3 score.py "$s" "$out"
python3 export.py "$out"
python3 failure_stage.py "$s" "$out"
for name in coverage held mapping overlay fiction admission diagnostic;do
    cmp "$out/$name.csv" "$notes/evidence-hold/$name.csv"
done
