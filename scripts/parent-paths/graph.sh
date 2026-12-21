#!/bin/bash
source "$(dirname "$0")/env.sh"
db=$1 out=$2
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$out/parent-build"
cp parents_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$out/parent-build/"
cd ../../evidence
export TRIAL_DIR="$out"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/parent-build/*.go
go test -count=1 -race -v "${flags[@]}" -run '^TestRepeatedTerm$' "$out"/parent-build/*.go
go test -count=1 -timeout 20m -v "${flags[@]}" -run '^TestParentPaths$' "$out"/parent-build/*.go
