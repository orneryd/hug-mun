#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3
notes=$PWD/../../notes/ai-generated
mkdir "$graph"
bash ../name-register/hashes.sh "$s/name-register-v1/full" "$s/name-register-v1/replay"|diff - "$notes/name-register/hashes.txt"
bash ../bound-reader/hashes.sh "$s/bound-reader-v1/parsed" "$s/bound-reader-v1/replay"|diff - "$notes/bound-reader/hashes.txt"
bash ../chain-reader/hashes.sh "$s/chain-reader-v1/final"|diff - "$notes/chain-reader/hashes.txt"
ln -s "$s/name-register-v1/full/input" "$s/name-register-v1/full/snapshots.json" "$graph/"
"$py" requests_follow.py "$s" "$graph"
