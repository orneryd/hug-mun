#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3
notes=$PWD/../../notes/ai-generated
bash ../bound-reader/hashes.sh "$s/bound-reader-v1/parsed" "$s/bound-reader-v1/replay"|diff - "$notes/bound-reader/hashes.txt"
"$py" parent_rank.py "$s" "$out"
"$py" joint.py "$s" "$notes" "$out"
"$py" audit.py "$s" "$out"
"$py" choices.py "$out"
