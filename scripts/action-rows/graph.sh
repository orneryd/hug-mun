#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
actionCode=$PWD
source ../mention-calendar/env.sh
cd "$actionCode"
s=$1 db=$2 dest=$3 parsed=$4
prior=$s/claim-anchors-v1/verified
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$dest" "$dest/build"
cp index_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$dest/build/"
ln -s "$parsed" "$dest/parsed"
ln -s "$prior/input" "$prior/snapshots.json" "$dest/"
cp "$prior/run.mod" "$prior/run.sum" "$dest/"
cd ../../evidence
go mod edit -modfile="$dest/run.mod" -replace github.com/orneryd/nornicdb="$db"
export TRIAL_DIR="$dest"
flags=(-mod=readonly -modfile="$dest/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$dest"/build/*.go
go test -race -count=1 -v "${flags[@]}" -run '^Test(ActionGraph|KnownAt)$' "$dest"/build/*.go
if [[ ${5:-} == fixture ]]; then exit 0; fi
go test -count=1 -timeout 25m -v "${flags[@]}" -run '^TestAllActionGraphs$' "$dest"/build/*.go
