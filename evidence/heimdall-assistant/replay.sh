#!/usr/bin/env bash
# Usage: bash replay.sh /path/to/pinned/NornicDB /path/to/router-8.json /new/output
set -euo pipefail
db=$(cd "$1" && pwd -P)
model=$(cd "$(dirname "$2")" && pwd -P)/$(basename "$2")
mkdir "$3"
out=$(cd "$3" && pwd -P)
cd "$(dirname "$0")"
test "$(git -C "$db" rev-parse HEAD)" = b883a448b5d36704bb82cf041e24e381317e94ce
git -C "$db" diff --quiet HEAD -- pkg go.mod go.sum
export GOWORK=off
cp ../go.mod "$out/run.mod"
cp ../go.sum "$out/run.sum"
grep '^github.com/orneryd/nornic-badger/v4 v4.0.0-20261220144525-8256a152f1a5' "$db/go.sum" >>"$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace "github.com/orneryd/nornicdb=$db" \
 -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
export GOFLAGS="-modfile=$out/run.mod"
mkdir "$out/plugins"
bash build.sh "$model" "$out/plugins/assistant.so"
go build -mod=readonly -tags "${TAGS:-noui,nolocalllm}" -o "$out/demo" ./demo
NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true "$out/demo" "$out/plugins"
