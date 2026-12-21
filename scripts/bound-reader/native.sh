#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 db=$2 py=$3 out=$4
prior=$s/chain-reader-v1/final
bash ../chain-reader/hashes.sh "$prior" | diff - ../../notes/ai-generated/chain-reader/hashes.txt
bash ../topic-query/rebuild.sh "$s" "$db" "$out" "$py" "$s/question-clauses-v1/replay" "$prior"
"$py" ../topic-query/controlled.py "$out"
cmp "$prior/controlled.csv" "$out/controlled.csv"
unset FIELD_SELECTION
bash ../field-observations/graph.sh "$s" "$db" "$out-fields" "$s/field-observations-v1/parsed"
cmp "$out-fields/fields.jsonl" "$s/field-observations-v1/final/fields.jsonl"
