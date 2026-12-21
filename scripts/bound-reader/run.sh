#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 parsed=$3 out=$4
notes=$PWD/../../notes/ai-generated
bash fixtures.sh "$s" "$out"
"$py" controls.py "$out"
"$py" fragment.py "$s" "$notes" "$out"
"$py" bound_search.py "$s" "$parsed" "$out"
"$py" supplemental.py "$s" "$out"
"$py" measure_bound.py "$s" "$notes" "$out"
