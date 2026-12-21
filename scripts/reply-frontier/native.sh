#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
x=$1 t=$2 out=$3 db=$4 py=$5
export GOMAXPROCS=3 GOWORK=off PRIOR=$x OUT=$out
bash "$dir/../exchange-reserve/verify.sh" "$x"
mkdir -p "$out/build" "$out/routes"
"$py" "$dir/starts.py" "$x" "$t" "$out" "$db"
cp "$dir/../evidence-hold/graph.go" "$dir/../reply-paths/reply_test.go" "$out/build/"
cp "$dir/frontier_test.go.txt" "$out/build/frontier_test.go"
cp "$x/run.mod" "$x/run.sum" "$out/"
cd "$dir/../../evidence"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
flags=(-mod=readonly -modfile="$out/run.mod" -overlay="$out/overlay.json" -tags noui,nolocalllm)
go test -count=1 -v -timeout 30m "${flags[@]}" -run '^TestFrontier$' "$out"/build/*.go
