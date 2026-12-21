#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 db=$2 py=$3 out=$4
notes=$PWD/../../notes/ai-generated
bash ../topic-query/rebuild.sh "$s" "$db" "$out" "$py" "$s/question-clauses-v1/replay" "$s/topic-query-v1/cost"
"$py" read_chain.py "$s" "$notes" "$out"
"$py" reports.py "$notes" "$out"
"$py" ../topic-query/controlled.py "$out"
