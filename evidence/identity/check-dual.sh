#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Dual.olean" -c "$LEAN_PATH/Dual.c" Dual.lean
lean -DwarningAsError=true -c "$LEAN_PATH/DualMain.c" DualMain.lean
lean -DwarningAsError=true CheckDual.lean > "$LEAN_PATH/dual-axioms.txt"
leanc -O2 -o "$LEAN_PATH/dual" "$LEAN_PATH/Occurrence.c" "$LEAN_PATH/Dual.c" "$LEAN_PATH/DualMain.c"
python3 check_proofs.py "$LEAN_PATH/dual-axioms.txt" Dual Dual 17
