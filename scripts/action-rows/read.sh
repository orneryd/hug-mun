#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 prior=$3 out=$4
notes=$PWD/../../notes/ai-generated
"$py" select_rows.py "$s" "$notes" "$prior" "$out"
"$py" evaluate_rows.py "$s" "$notes" "$out"
