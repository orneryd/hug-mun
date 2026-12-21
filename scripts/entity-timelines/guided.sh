#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")/.." && pwd)
export TRIAL_DIR=$2 GOWORK=off GOMAXPROCS=3
cd "$dir/../evidence"
mkdir -p "$2/retrieval" "$2/walks"
ln -s "$1/queries" "$2/queries"
cp "$dir/evidence-hold/graph.go" "$dir/reply-paths/reply_test.go" "$2/retrieval/"
go test -count=1 -mod=readonly -modfile="$2/run.mod" -tags noui,nolocalllm -timeout 30m -run '^TestSnapshots$' "$2"/retrieval/*.go
diff -qr "$1/walks" "$2/walks"
