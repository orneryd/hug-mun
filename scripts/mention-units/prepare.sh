#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3
prev=$s/clause-paths-v1
notes=$PWD/../../notes/ai-generated
bash ../clause-paths/hashes.sh "$prev/replay"|diff - "$notes/clause-paths/hashes.txt"
bash ../parent-paths/hashes.sh "$s/parent-paths-v1/replay"|diff - "$notes/parent-paths/hashes.txt"
cmp "$prev/graph/actions.jsonl" "$s/action-rows-v1/replay/actions.jsonl"
diff -qr "$prev/graph/spans" "$s/action-rows-v1/replay/spans"
"$py" prepare.py "$s" "$notes" "$out"
