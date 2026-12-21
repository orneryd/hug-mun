#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3 out=$4
notes=$PWD/../../notes/ai-generated
mkdir "$out/build"
cp "$graph"/{run.mod,run.sum} "$out/"
cp ../claim-anchors/native_test.go ../evidence-hold/graph.go "$out/build/"
"$py" ../evidence-rows/police_rows.py "$s" "$out"
bash ../evidence-rows/views.sh "$out"
"$py" ../parent-paths/joint.py "$s" "$notes" "$out"
"$py" ../parent-paths/choices.py "$out"
for f in pairs.csv changed.csv joint.json clocks.csv views.json domains.json;do cmp "$out/$f" "$s/parent-paths-v1/replay/$f";done
"$py" fiction.py "$s" "$notes" "$graph" "$out"
