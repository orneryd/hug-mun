#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/LinkedAction.olean" LinkedAction.lean
lean -DwarningAsError=true LinkedActionMain.lean
lean -DwarningAsError=true CheckLinkedAction.lean > "$LEAN_PATH/linked-action.txt"
python3 check_proofs.py "$LEAN_PATH/linked-action.txt" LinkedAction LinkedAction 8
