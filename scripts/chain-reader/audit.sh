#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3
notes=$PWD/../../notes/ai-generated
"$py" grade_chain.py "$s" "$notes" "$out"
"$py" compare.py "$s" "$notes" "$out"
"$py" measure_fields.py "$s" "$out"
