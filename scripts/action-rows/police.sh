#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 prior=$3 out=$4
notes=$PWD/../../notes/ai-generated
"$s/event-equivalence-v1/parse-env/bin/python" incident.py "$notes/temporal-agreement/reports.csv" "$out"
"$py" ../evidence-rows/police_rows.py "$s" "$out"
bash ../evidence-rows/views.sh "$out"
cmp "$prior/domains.json" "$out/domains.json"
cmp "$prior/views.json" "$out/views.json"
"$py" ../topic-query/controlled.py "$out"
cmp "$prior/controlled.csv" "$out/controlled.csv"
