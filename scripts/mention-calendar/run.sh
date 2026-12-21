#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1
db=$2
out=$3
py=$4
qa=$5
notes=$PWD/../../notes/ai-generated
mkdir "$out"
"$py" partition.py "$s" "$notes" "$qa" "$out"
bash native.sh "$db" "$s/claim-anchors-v1/verified" "$out"
"$py" rank.py "$s" "$notes" "$qa" "$out"
"$py" ../evidence-rows/police_rows.py "$s" "$out"
bash ../evidence-rows/views.sh "$out"
cmp "$out/domains.json" "$qa/domains.json"
"$py" grade.py "$s" "$notes" "$out"
