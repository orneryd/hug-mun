#!/usr/bin/env bash
# Run with a private source export, separate grade directory and local modfile.
set -euo pipefail
umask 077
: "${STORY_DIR:?data}" "${STORY_GRADE:?original labels}" "${STORY_DB:?database checkout}"
cd "$(dirname "$0")/../../evidence"
test "$(git -C "$STORY_DB" rev-parse HEAD^{tree})" = 7312dfb63eba3853fd43f4677fe3127221f9fdb3
git -C "$STORY_DB" diff --quiet HEAD --
export NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true NORNICDB_VECTOR_CPU_BRUTE_MAX_N=1000
export GOWORK=off GOMAXPROCS=3 DUAL_RUN=1
labels="$STORY_GRADE"
unset STORY_GRADE
m="$STORY_DIR/replay.mod"
args=(-tags=storykeys,noui,nolocalllm -modfile="$m" -mod=readonly -timeout=5m -count=1)
if [ "${1:-}" = embed ]; then
  go test "${args[@]}" -run '^TestDualVectors$' ./heimdall-dials -v
  exit
fi
capture() {
  go test "${args[@]}" "$@" -run '^TestDualSearch$|^TestDialVotes$|^TestStory$/^fiction$' -v ./storykeys
}
capture
(cd "$STORY_DIR" && shasum -a 256 [AB]*.reads fiction.{answers,search,admitted} fiction.*.rows > dual.sha256)
STORY_GRADE="$labels" go test "${args[@]}" -run '^TestDualScore$' ./storykeys
capture -race
(cd "$STORY_DIR" && shasum -a 256 -c dual.sha256)
STORY_GRADE="$labels" go test "${args[@]}" -race -run '^TestDualScore$' ./storykeys
go vet -mod=readonly -modfile="$m" -tags=storykeys,noui,nolocalllm ./storykeys ./heimdall-dials
