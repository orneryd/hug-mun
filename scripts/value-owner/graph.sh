#!/bin/bash
source "$(dirname "$0")/env.sh"
db=$1 out=$2
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$out/build"
cp owner_test.go ../entity-hops/links_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$out/build/"
cd ../../evidence
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
export TRIAL_DIR="$out"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -race -count=1 -v "${flags[@]}" -run '^Test(Owners|Distinct|KnownAt)$' "$out"/build/*.go
go test -count=1 -timeout 30m -v "${flags[@]}" -run '^TestHistories$' "$out"/build/*.go
