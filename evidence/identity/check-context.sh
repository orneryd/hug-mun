#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Context.olean" -c "$LEAN_PATH/Context.c" Context.lean
lean -DwarningAsError=true -c "$LEAN_PATH/ContextMain.c" ContextMain.lean
lean -DwarningAsError=true CheckContext.lean > "$LEAN_PATH/context-axioms.txt"
leanc -O2 -o "$LEAN_PATH/context" "$LEAN_PATH/Occurrence.c" "$LEAN_PATH/Dual.c" "$LEAN_PATH/Context.c" "$LEAN_PATH/ContextMain.c"
python3 check_proofs.py "$LEAN_PATH/context-axioms.txt" Context HistoryContext 10
