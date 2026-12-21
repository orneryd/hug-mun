#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3
notes=$PWD/../../notes/ai-generated
(cd "$s/action-rows-v1/main";head -1 "$notes/action-rows/hashes.txt"|shasum -a 256 -c -)
bash ../name-register/hashes.sh "$s/name-register-v1/full" "$s/name-register-v1/replay"|diff - "$notes/name-register/hashes.txt"
bash ../chain-reader/hashes.sh "$s/chain-reader-v1/final"|diff - "$notes/chain-reader/hashes.txt"
mkdir "$out"
prior=$s/clause-paths-v1/graph
ln -s "$prior/input" "$prior/snapshots.json" "$out/"
cp "$prior/run.mod" "$prior/run.sum" "$out/"
"$py" build_links.py "$s" "$out"
