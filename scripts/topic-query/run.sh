#!/bin/bash
source "$(dirname "$0")/../mention-calendar/env.sh"
s=$1
v=$2
prior=$3
out=$4
py=$5
notes=$PWD/../../notes/ai-generated
cd ../topic-query
"$py" retrieve.py "$s" "$notes" "$v" "$prior" "$out"
"$py" assess.py "$s" "$notes" "$out"
"$py" controlled.py "$out"
