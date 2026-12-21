#!/bin/bash
source "$(dirname "$0")/env.sh"
export TRIAL_DIR=$1
cp dispute_test.go "$1/build/"
cd ../../evidence
flags=(-mod=readonly -modfile="$1/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$1"/build/*.go
go test -race -count=1 -v "${flags[@]}" -run '^TestDisputedOutsideList$' "$1"/build/*.go
go test -count=1 -v "${flags[@]}" -run '^TestAllDisputes$' "$1"/build/*.go
