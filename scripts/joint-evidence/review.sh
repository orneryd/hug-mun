#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1
prior=${1:?find-prior}
out=${2:?run}
folder=${3:?fresh reviewer directory}
model=${4:?absolute GGUF or saved votes CSV}
cd "$(dirname "$0")"
source ./paths.sh
export TRAVEL_TEST="$folder.test"
args=(-tags noui,nolocalllm -mod=readonly -modfile="$prior/run.mod")
files=(../scripts/find-prior/repair/{main.go,main_test.go,queue_test.go,transaction_test.go,atomic_test.go,groups_test.go,travel_test.go})
(cd ../../evidence
go test "${@:5}" -c -o "$TRAVEL_TEST" "${args[@]}" "${files[@]}"
go vet "${args[@]}" "${files[@]}")
python3 advice.py "$out" "$folder" "$model"
