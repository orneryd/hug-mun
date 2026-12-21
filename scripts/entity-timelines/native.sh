#!/bin/bash
set -eu
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
w=$1 out=$2 db=$3
export TIMELINES="$out" CURSOR="$w" GOMAXPROCS=3 GOWORK=off
mkdir -p "$out/streams" "$out/build"
cp "$w/run.mod" "$w/run.sum" "$out/"
cp "$dir/../logical-cursor/native_test.go.txt" "$out/build/base_test.go"
cp "$dir/timeline_test.go.txt" "$out/build/timeline_test.go"
cd "$dir/../../evidence"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -race -count=1 "${flags[@]}" -run '^TestAcrossConversations$' "$out"/build/*.go
go test -count=1 -timeout 30m -v "${flags[@]}" -run '^Test(AcrossConversations|Timelines)$' "$out"/build/*.go
