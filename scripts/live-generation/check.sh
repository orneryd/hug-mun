#!/bin/bash
set -eu
c=$(cd "$(dirname "$0")" && pwd)
u=$(cd "$1" && pwd)
models=$(cd "$2" && pwd)
cd "$c/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$u/graph/run.mod"
for bits in 8 2;do
 export ASSISTANT_MODEL="$models/router-$bits.json"
 go test -count=1 -mod=readonly -tags noui,nolocalllm,hugmunlive -run '^TestLive' -coverprofile="$u/coverage-$bits" .
 go test -race -count=1 -mod=readonly -tags noui,nolocalllm,hugmunlive -run '^TestLive' .
done
go vet -mod=readonly -tags noui,nolocalllm,hugmunlive .
go vet -mod=readonly -tags noui,nolocalllm,hugmunlive "$u/driver.go"
