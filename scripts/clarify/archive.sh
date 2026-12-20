#!/bin/bash
set -euo pipefail
umask 077
export GOWORK=off GOMAXPROCS=1
prior=${1:?find-prior}
export CLARIFY_RUN=${2:?absolute output}
export GROUP_RUN="$CLARIFY_RUN/vehiclesRun"
unset CLARIFY_DEST
cd "$(dirname "$0")/../../evidence"
args=(-tags noui,nolocalllm -mod=readonly -modfile="$prior/run.mod")
files=(../scripts/find-prior/repair/{main.go,main_test.go,queue_test.go,transaction_test.go,atomic_test.go,groups_test.go,clarification_test.go})
go vet "${args[@]}" "${files[@]}"
go test -count=1 -v "${args[@]}" -run '^TestClarificationArchive$' "${files[@]}"
export CLARIFY_DEST="$CLARIFY_RUN/database"
go test -race -count=1 -v "${args[@]}" -run '^TestClarificationArchive$' "${files[@]}"
