#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Fields.olean" Fields.lean
lean -DwarningAsError=true FieldsMain.lean
lean -DwarningAsError=true CheckFields.lean > "$LEAN_PATH/fields-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/fields-axioms.txt" Fields Fields 9
