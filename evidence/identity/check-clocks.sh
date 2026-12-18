#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Clocks.olean" -c "$LEAN_PATH/Clocks.c" Clocks.lean
lean -DwarningAsError=true -c "$LEAN_PATH/ClocksMain.c" ClocksMain.lean
lean -DwarningAsError=true CheckClocks.lean > "$LEAN_PATH/clocks-axioms.txt"
leanc -O2 -o "$LEAN_PATH/clocks" "$LEAN_PATH/Clocks.c" "$LEAN_PATH/ClocksMain.c"
python3 check_proofs.py "$LEAN_PATH/clocks-axioms.txt" Clocks Clocks 17
