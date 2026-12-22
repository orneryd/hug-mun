#!/bin/bash
# The original timeline test loads user reports only. Compile its reply-inclusive
# variant privately so all membership and fault checks run on both message roles.
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
w=$1 out=$2 db=$3
export TIMELINES="$out" CURSOR="$w" GOMAXPROCS=3 GOWORK=off
mkdir -p "$out/streams" "$out/build"
cp "$w/run.mod" "$w/run.sum" "$out/"
cp "$dir/../logical-cursor/native_test.go.txt" "$out/build/base_test.go"
src="$dir/../entity-timelines/timeline_test.go.txt"
test "$(grep -Fc 'range in.Reports {' "$src")" = 1
sed 's/range in.Reports {/range append(in.Reports, in.Replies...) {/' "$src" > "$out/build/timeline_test.go"
cd "$dir/../../evidence"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -race -count=1 "${flags[@]}" -run '^TestAcrossConversations$' "$out"/build/*.go
go test -count=1 -timeout 30m -v "${flags[@]}" -run '^Test(AcrossConversations|Timelines)$' "$out"/build/*.go >"$out/native.log" 2>&1
(cd "$out"; export LC_ALL=C; shasum -a 256 features/*.json admitted/*.json streams/*.json >native.sha)
