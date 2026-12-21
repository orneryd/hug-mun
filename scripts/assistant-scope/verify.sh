#!/bin/bash
# Run after check.sh. Report each outcome even when one model regresses.
set -eu
s=$(cd "$(dirname "$0")" && pwd)
w=$(cd "$1" && pwd)
cd "$s/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$w/graph/run.mod"
rc=0
for name in published retain joint flat; do
 d="$w/$name-scope"
 export ASSISTANT_MODEL="$w/$name.json" ASSISTANT_PREDICTIONS="$w/$name.jsonl"
 echo "$name"
 go test -count=1 -tags noui,nolocalllm -mod=readonly "$d"/*.go || rc=1
 go test -race -count=1 -tags noui,nolocalllm -mod=readonly "$d"/*.go || rc=1
 go vet -tags noui,nolocalllm -mod=readonly "$d"/*.go || rc=1
done
exit "$rc"
