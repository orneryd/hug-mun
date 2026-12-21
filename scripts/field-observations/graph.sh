#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 db=$2 out=$3 parsed=$4
prior=$s/claim-anchors-v1/verified
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$out" "$out/build"
cp observations_test.go selected_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$out/build/"
cp fields.cypher "$prior/run.mod" "$prior/run.sum" "$out/"
ln -s "$parsed" "$out/parsed"
ln -s "$prior/input" "$prior/snapshots.json" "$out/"
cd ../../evidence
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
export TRIAL_DIR="$out"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -race -count=1 -v "${flags[@]}" -run '^Test(VisibleObservation|KnownAt)$' "$out"/build/*.go
go test -count=1 -timeout 20m -v "${flags[@]}" -run '^TestAllObservations$' "$out"/build/*.go
