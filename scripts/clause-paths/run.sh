#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3 graph=$4 native=$5
bash prepare.sh "$s" "$py" "$out" "$graph"
bash reports.sh "$s" "$py" "$out" "$native"
"$py" grade_paths.py "$s" "$out" "$graph"
"$py" loss.py "$s" "$out" "$graph"
"$py" conflicts.py "$s" "$out"
