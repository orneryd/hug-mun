#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3 out=$4
notes=$PWD/../../notes/ai-generated
last=$s/mention-units-v1
bash ../mention-units/hashes.sh "$last" "$last/replay"|diff - "$notes/mention-units/hashes.txt"
bash ../bound-reader/hashes.sh "$s/bound-reader-v1/parsed" "$s/bound-reader-v1/replay"|diff - "$notes/bound-reader/hashes.txt"
bash ../chain-reader/hashes.sh "$s/chain-reader-v1/final"|diff - "$notes/chain-reader/hashes.txt"
mkdir "$out"
ln -s "$graph/input" "$out/"
"$py" retrieve_hints.py "$s" "$graph" "$out"
