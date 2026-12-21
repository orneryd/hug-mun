#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1
db=$2
out=$3
py=$4
prior=$5
base=$6
parser=$s/event-equivalence-v1/parse-env/bin/python
prev=$s/claim-anchors-v1/verified
notes=$PWD/../../notes/ai-generated
mkdir "$out"
"$parser" local_scope.py "$base" "$out"
"$parser" local_check.py "$notes" "$out"
bash ../evidence-rows/native.sh "$db" "$prev" "$out"
"$py" read_rows.py "$prior" "$prev" "$out"
"$py" ../evidence-rows/police_rows.py "$s" "$out"
bash ../evidence-rows/views.sh "$out"
cmp "$out/domains.json" "$prior/domains.json"
"$py" assess_reads.py "$s" "$prior" "$out" "$notes"
"$py" diagnostic.py "$base" "$out"
