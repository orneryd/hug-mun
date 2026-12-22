#!/usr/bin/env bash
# Use absolute paths. Export and embed separately. No network model calls here.
set -euo pipefail
umask 077
: "${STORY_DIR:?prepared inputs}" "${STORY_GRADE:?separate source labels}" "${STORY_DB:?NornicDB checkout}"
cd "$(dirname "$0")/../../evidence"
test "$(git -C "$STORY_DB" rev-parse HEAD^{tree})" = 7312dfb63eba3853fd43f4677fe3127221f9fdb3
git -C "$STORY_DB" diff --quiet HEAD --
export NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true NORNICDB_VECTOR_CPU_BRUTE_MAX_N=1000
export GOMAXPROCS=3 GOWORK=off
labels="$STORY_GRADE"
unset STORY_GRADE
mod="$STORY_DIR/replay.mod"
cp go.mod "$mod"
cp go.sum "$STORY_DIR/replay.sum"
go mod edit -modfile="$mod" -replace github.com/orneryd/nornicdb="$STORY_DB" \
  -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
go mod download -modfile="$mod" github.com/dgraph-io/badger/v4
opts=(-tags=storykeys,noui,nolocalllm -modfile="$mod" -mod=readonly -timeout=5m -count=1)
go test "${opts[@]}" -run '^Test(Story|Reject|Presentation)$' ./storykeys
STORY_ALL=1 go test "${opts[@]}" -run '^TestInventory$' ./storykeys
(cd "$STORY_DIR"; shasum -a 256 *.answers *.search *.admitted *.rows > deliveries.sha256)
STORY_GRADE="$labels" go test "${opts[@]}" -run '^Test(Score|SourceIDs)$' ./storykeys
(cd "$STORY_DIR"; shasum -a 256 -c deliveries.sha256)
go test "${opts[@]}" -race -run '^Test(Story|Reject|Presentation)$' ./storykeys
STORY_GRADE="$labels" go test "${opts[@]}" -race -run '^Test(Score|SourceIDs)$' ./storykeys
go vet -mod=readonly -modfile="$mod" -tags=storykeys,noui,nolocalllm ./storykeys ./heimdall-dials
(cd "$STORY_DIR"; shasum -a 256 -c deliveries.sha256)
