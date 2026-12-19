#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Requery.olean" Requery.lean
lean -DwarningAsError=true RequeryMain.lean
lean -DwarningAsError=true CheckRequery.lean > "$LEAN_PATH/requery.txt"
python3 check_proofs.py "$LEAN_PATH/requery.txt" Requery Requery 6
