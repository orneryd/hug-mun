#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3 graph=$4
"$py" -m unittest -v test_clauses
"$py" conflicts.py "$s" "$out"
cmp "$graph/actions.jsonl" "$s/action-rows-v1/replay/actions.jsonl"
diff -qr "$graph/spans" "$s/action-rows-v1/replay/spans"
bash hashes.sh "$out"|diff - ../../notes/ai-generated/clause-paths/hashes.txt
