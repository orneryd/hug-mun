#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 db=$2 py=$3 parsed=$4 out=$5
notes=$PWD/../../notes/ai-generated
cursor=$out-follow
unset FIELD_SELECTION
bash graph.sh "$s" "$db" "$out" "$parsed"
bash ../action-rows/police.sh "$s" "$py" "$s/topic-query-v1/cost" "$out"
"$py" retrieve.py "$s" "$notes" "$out"
bash select.sh "$s" "$db" "$cursor" "$parsed" "$out"
"$py" follow.py "$s" "$out" "$cursor"
"$py" report_refs.py "$notes" "$out"
"$py" expand.py "$s" "$out" "$cursor"
"$py" audit.py "$s" "$notes" "$out"
"$py" audit.py "$s" "$notes" "$out" "$cursor"
"$py" lookup_score.py "$s" "$cursor"
