#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Shared.olean" -c "$LEAN_PATH/Shared.c" Shared.lean
lean -DwarningAsError=true -c "$LEAN_PATH/SharedMain.c" SharedMain.lean
lean -DwarningAsError=true CheckShared.lean > "$LEAN_PATH/shared-axioms.txt"
leanc -O2 -o "$LEAN_PATH/shared" "$LEAN_PATH/Shared.c" "$LEAN_PATH/SharedMain.c"
python3 check_proofs.py "$LEAN_PATH/shared-axioms.txt" Shared Shared 8
