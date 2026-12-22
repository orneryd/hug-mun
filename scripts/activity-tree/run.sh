#!/usr/bin/env bash
# No answer generation. Both label exports stay outside the capture process.
set -euo pipefail
umask 077
: "${STORY_DIR:?data}" "${STORY_GRADE:?original labels}" "${STORY_DB:?database checkout}"
cd "$(dirname "$0")/../../evidence"
test "$(git -C "$STORY_DB" rev-parse HEAD^{tree})" = 7312dfb63eba3853fd43f4677fe3127221f9fdb3
git -C "$STORY_DB" diff --quiet HEAD --
export NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true NORNICDB_VECTOR_CPU_BRUTE_MAX_N=1000
export GOWORK=off GOMAXPROCS=3 TREE_RUN=1
extra=(01 02 08 13)
if [[ ${MULTI_RUN:-} = 1 ]]; then extra=(01 02 07 08 13 17); fi
if [[ ${RANK_CHAINS:-} = 1 ]]; then
  export MULTI_RUN=1
  extra=(01 02 06 07 08 09 13 17)
fi
labels="$STORY_GRADE"
overlay="${TREE_OVERLAY:-}"
unset STORY_GRADE TREE_OVERLAY
m="$STORY_DIR/replay.mod"
args=(-tags=storykeys,noui,nolocalllm -modfile="$m" -mod=readonly -timeout=10m -count=1)
if [ "${1:-}" = embed ]; then
  go test "${args[@]}" -run '^TestTreeVectors$' ./heimdall-dials -v
  exit
fi
capture() {
  go test "${args[@]}" "$@" -run '^TestTree(Search|Votes|Namesakes|Independent|Ranked)$|^TestStory$/^fiction$' -v ./storykeys
}
score() {
  STORY_GRADE="$1" go test "${args[@]}" "${@:2}" -run '^TestTreeScore$' ./storykeys
}
capture
(cd "$STORY_DIR" && shasum -a 256 [AB]*.tree fiction.{answers,search,admitted} fiction.*.rows > tree.sha256)
python3 ../scripts/activity-tree/versions.py "$labels" "${overlay:?corrected rubric root}" "$STORY_DIR/../corrected" "${extra[@]}" > "$STORY_DIR/versions.json"
score "$labels"
cp "$STORY_DIR/tree.json" "$STORY_DIR/original.json"
score "$STORY_DIR/../corrected"
cmp "$STORY_DIR/original.json" "$STORY_DIR/tree.json"
capture -race
(cd "$STORY_DIR" && shasum -a 256 -c tree.sha256)
score "$labels" -race
cmp "$STORY_DIR/original.json" "$STORY_DIR/tree.json"
go vet -mod=readonly -modfile="$m" -tags=storykeys,noui,nolocalllm ./storykeys ./heimdall-dials
