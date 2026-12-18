#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Attributes.olean" Attributes.lean
lean -DwarningAsError=true AttributesMain.lean
lean -DwarningAsError=true CheckAttributes.lean > "$LEAN_PATH/attributes-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/attributes-axioms.txt" Attributes Attributes 10
