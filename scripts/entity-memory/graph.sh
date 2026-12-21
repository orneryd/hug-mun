#!/bin/bash
set -euo pipefail
export GOMAXPROCS=3 GOWORK=off
umask 077
db=$1
prior=$2
dst=$3
cd "$(dirname "$0")"
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$dst/build"
cp history_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$dst/build/"
for name in results.jsonl snapshots.json input;do ln -s "$prior/$name" "$dst/$name";done
cd ../../evidence
cp "$prior/run.mod" "$dst/run.mod"
cp "$prior/run.sum" "$dst/run.sum"
go mod edit -modfile="$dst/run.mod" -replace github.com/orneryd/nornicdb="$db"
TRIAL_DIR="$dst" go test -timeout 25m -count=1 -v -mod=readonly -modfile="$dst/run.mod" -tags noui,nolocalllm -run 'TestIsolationFixture|TestKnownAt|TestHistory' "$dst"/build/*.go
