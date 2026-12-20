#!/bin/bash
set -euo pipefail
export GOWORK=off GOMAXPROCS=2
cd "$(dirname "$0")/../../evidence"
dir=../scripts/find-prior/repair
files=("$dir"/{main,main_test,queue_test,transaction_test,atomic_test,path_gate_test}.go)
args=(-mod=readonly -modfile="$1/run.mod" -tags noui,nolocalllm)
go vet "${args[@]}" "${files[@]}"
go test "${args[@]}" -race -c -o "$2/test" "${files[@]}"
"$2/test" -test.run '^Test(Admission|PathEpoch)$'
go test "${args[@]}" -count=1 -run '^Test(Admission|PathEpoch)$' "${files[@]}"
