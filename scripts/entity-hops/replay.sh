#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 db=$3 graph=$4 out=$5
bash prepare.sh "$s" "$py" "$graph"
bash graph.sh "$db" "$graph"
bash run.sh "$s" "$py" "$graph" "$out"
bash grade.sh "$s" "$py" "$out"
bash extend.sh "$s" "$py" "$graph" "$out"
bash fiction.sh "$s" "$py" "$out"
bash continue.sh "$s" "$py" "$out"
