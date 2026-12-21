#!/bin/bash
source "$(dirname "$0")/env.sh"
db=$1
prior=$2
dst=$3
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$dst/build"
cp calendar_test.go boundaries_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$dst/build/"
for name in snapshots.json input;do ln -s "$prior/$name" "$dst/$name";done
cd ../../evidence
cp "$prior/run.mod" "$dst/run.mod"
cp "$prior/run.sum" "$dst/run.sum"
go mod edit -modfile="$dst/run.mod" -replace github.com/orneryd/nornicdb="$db"
export TRIAL_DIR="$dst"
flags=(-count=1 -mod=readonly -modfile="$dst/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]:1}" "$dst"/build/*.go
go test -timeout 20m -v "${flags[@]}" -run 'TestCalendar|TestKnownAt|TestAxisBoundary' "$dst"/build/*.go
