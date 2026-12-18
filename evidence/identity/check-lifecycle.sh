#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Lifecycle.olean" Lifecycle.lean
lean -DwarningAsError=true LifecycleMain.lean
lean -DwarningAsError=true CheckLifecycle.lean > "$LEAN_PATH/lifecycle.txt"
python3 check_proofs.py "$LEAN_PATH/lifecycle.txt" Lifecycle Lifecycle 13
