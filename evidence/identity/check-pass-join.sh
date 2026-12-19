#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/PassJoin.olean" PassJoin.lean
lean -DwarningAsError=true PassJoinMain.lean
lean -DwarningAsError=true CheckPassJoin.lean > "$LEAN_PATH/pass-join.txt"
python3 check_proofs.py "$LEAN_PATH/pass-join.txt" PassJoin PassJoin 10
