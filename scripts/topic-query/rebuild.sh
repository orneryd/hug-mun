#!/bin/bash
source "$(dirname "$0")/../mention-calendar/env.sh"
s=$1
db=$2
out=$3
py=$4
qa=$5
control=$6
mkdir "$out"
"$py" partition.py "$s" "$PWD/../../notes/ai-generated" "$qa" "$out"
bash native.sh "$db" "$s/claim-anchors-v1/verified" "$out"
cmp "$control/native.jsonl" "$out/native.jsonl"
"$py" ../evidence-rows/police_rows.py "$s" "$out"
bash ../evidence-rows/views.sh "$out"
cmp "$control/domains.json" "$out/domains.json"
cmp "$control/views.json" "$out/views.json"
