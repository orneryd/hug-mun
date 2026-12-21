#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3 native=$4
notes=$PWD/../../notes/ai-generated
cp "$native"/{domains.json,views.json,controlled.csv} "$out/"
"$s/event-equivalence-v1/parse-env/bin/python" fixture.py "$notes" "$out"
"$py" reports.py "$s" "$notes" "$out"
"$py" ../parent-paths/joint.py "$s" "$notes" "$out"
"$py" ../parent-paths/choices.py "$out"
for f in pairs.csv changed.csv fragments.csv joint.json clocks.csv;do cmp "$out/$f" "$s/parent-paths-v1/replay/$f";done
