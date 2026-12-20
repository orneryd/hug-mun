#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Reconsider.olean" Reconsider.lean
lean -DwarningAsError=true ReconsiderMain.lean
lean -DwarningAsError=true CheckReconsider.lean > "$LEAN_PATH/reconsider.txt"
python3 check_proofs.py "$LEAN_PATH/reconsider.txt" Reconsider Reconsider 7
