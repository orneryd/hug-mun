#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3 graph=$4
notes=$PWD/../../notes/ai-generated
prior=$s/parent-paths-v1/replay
bash ../parent-paths/hashes.sh "$prior"|diff - "$notes/parent-paths/hashes.txt"
bash ../bound-reader/hashes.sh "$s/bound-reader-v1/parsed" "$s/bound-reader-v1/replay"|diff - "$notes/bound-reader/hashes.txt"
bash ../action-rows/hashes.sh "$s/action-rows-v1/replay"|diff - "$notes/action-rows/hashes.txt"
cmp "$s/action-rows-v1/replay/actions.jsonl" "$graph/actions.jsonl"
mkdir "$out"
ln -s "$graph/input" "$out/input"
"$py" select_paths.py "$s" "$graph" "$out"
