#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3 out=$4
"$py" grade_register.py "$s" "$graph" "$out"
bash fiction.sh "$s" "$py" "$graph" "$out"
"$py" episodes.py "$s" "$out"
