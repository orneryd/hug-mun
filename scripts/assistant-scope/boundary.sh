#!/bin/bash
set -eu
s=$(cd "$(dirname "$0")" && pwd)
w=$(cd "$1" && pwd)
cd "$s/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$w/graph/run.mod"
for name in retain flat joint; do
 d="$w/$name-scope"
 cp "$s/boundary.go.txt" "$d/boundary_test.go"
 export ASSISTANT_MODEL="$w/$name.json" ASSISTANT_PREDICTIONS="$w/$name.jsonl"
 go test -count=1 -tags noui,nolocalllm -mod=readonly -run '^Test(HistoryAndRecordSeparation|PossessiveCandidates)$' "$d"/*.go
 go test -count=1 -race -tags noui,nolocalllm -mod=readonly -run '^Test(HistoryAndRecordSeparation|PossessiveCandidates)$' "$d"/*.go
 go vet -tags noui,nolocalllm -mod=readonly "$d"/*.go
done
