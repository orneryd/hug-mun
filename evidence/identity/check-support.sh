#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Support.olean" Support.lean
lean -DwarningAsError=true SupportMain.lean
lean -DwarningAsError=true CheckSupport.lean > "$LEAN_PATH/support.txt"
python3 check_proofs.py "$LEAN_PATH/support.txt" Support Support 8
