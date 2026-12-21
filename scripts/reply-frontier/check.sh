#!/bin/bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
out=$1
export GOWORK=off GOMAXPROCS=3
cd "$dir/../../evidence"
cp "$dir/focused_test.go.txt" "$out/build/focused_test.go"
flags=(-mod=readonly -modfile="$out/run.mod" -overlay="$out/overlay.json" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -v -race -count=1 "${flags[@]}" -run '^Test(FrontierExample|Replies)$' "$out"/build/*.go
