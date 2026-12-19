#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Bindings.olean" Bindings.lean
lean -DwarningAsError=true BindingsMain.lean
lean -DwarningAsError=true CheckBindings.lean > "$LEAN_PATH/bindings.txt"
python3 check_proofs.py "$LEAN_PATH/bindings.txt" Bindings Bindings 8
