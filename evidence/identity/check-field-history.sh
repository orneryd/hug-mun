#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/FieldHistory.olean" FieldHistory.lean
lean -DwarningAsError=true FieldHistoryMain.lean
lean -DwarningAsError=true CheckFieldHistory.lean > "$LEAN_PATH/field-history.txt"
python3 check_proofs.py "$LEAN_PATH/field-history.txt" FieldHistory FieldHistory 12
