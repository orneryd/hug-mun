#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3 out=$4
mkdir "$out"
"$py" mention_view.py "$s" "$graph" "$out"
"$py" inspect_edges.py "$s" "$graph" "$out"
"$py" grade_units.py "$s" "$graph" "$out"
bash fiction.sh "$s" "$py" "$graph" "$out"
"$py" falsify.py "$s" "$graph" "$out"
"$py" checks.py "$graph" "$out" "$PWD/../../notes/ai-generated"
