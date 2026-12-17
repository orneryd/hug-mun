#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Relations.olean" -c "$LEAN_PATH/Relations.c" Relations.lean
lean -DwarningAsError=true -c "$LEAN_PATH/RelationsMain.c" RelationsMain.lean
lean -DwarningAsError=true CheckRelations.lean > "$LEAN_PATH/relations-axioms.txt"
leanc -O2 -o "$LEAN_PATH/relations" "$LEAN_PATH/Occurrence.c" "$LEAN_PATH/Dual.c" "$LEAN_PATH/Relations.c" "$LEAN_PATH/RelationsMain.c"
python3 check_proofs.py "$LEAN_PATH/relations-axioms.txt" Relations Relations 14
