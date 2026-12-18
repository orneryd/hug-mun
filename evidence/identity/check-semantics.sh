#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Semantics.olean" -c "$LEAN_PATH/Semantics.c" Semantics.lean
lean -DwarningAsError=true -c "$LEAN_PATH/SemanticsMain.c" SemanticsMain.lean
lean -DwarningAsError=true CheckSemantics.lean > "$LEAN_PATH/semantics-axioms.txt"
leanc -O2 -o "$LEAN_PATH/semantics" "$LEAN_PATH/Semantics.c" "$LEAN_PATH/SemanticsMain.c"
python3 check_proofs.py "$LEAN_PATH/semantics-axioms.txt" Semantics Semantics 11
