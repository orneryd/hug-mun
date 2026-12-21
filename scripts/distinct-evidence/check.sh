#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 notes=$PWD/../../notes/ai-generated
bash ../entity-hops/hashes.sh "$s/entity-hops-v1/combined" "$s/entity-hops-v1/final"|diff - "$notes/entity-hops/hashes.txt"
bash ../mention-units/hashes.sh "$s/mention-units-v1" "$s/mention-units-v1/replay"|diff - "$notes/mention-units/hashes.txt"
bash ../bound-reader/hashes.sh "$s/bound-reader-v1/parsed" "$s/bound-reader-v1/replay"|diff - "$notes/bound-reader/hashes.txt"
bash ../chain-reader/hashes.sh "$s/chain-reader-v1/final"|diff - "$notes/chain-reader/hashes.txt"
(cd "$s/action-rows-v1/main"; head -1 "$notes/action-rows/hashes.txt"|shasum -a 256 -c -)
