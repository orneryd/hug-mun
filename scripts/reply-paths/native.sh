#!/bin/bash
source "$(dirname "$0")/env.sh"
db=$1 prior=$2 out=$3
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$out/build" "$out/walks"
cp reply_test.go ../evidence-hold/graph.go "$out/build/"
cd ../../evidence
cp "$prior/run.mod" "$out/run.mod"
cp "$prior/run.sum" "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
export TRIAL_DIR="$out" GOWORK=off GOMAXPROCS=3
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -race -count=1 -v "${flags[@]}" -run '^TestReplies$' "$out"/build/*.go
go test -count=1 -timeout 30m -v "${flags[@]}" -run '^TestSnapshots$' "$out"/build/*.go
