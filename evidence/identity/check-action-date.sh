#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/ActionDate.olean" ActionDate.lean
lean -DwarningAsError=true ActionDateMain.lean
lean -DwarningAsError=true CheckActionDate.lean > "$LEAN_PATH/action-date.txt"
python3 check_proofs.py "$LEAN_PATH/action-date.txt" ActionDate ActionDate 5
