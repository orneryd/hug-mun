#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Fields.olean" Fields.lean
lean -DwarningAsError=true -o "$LEAN_PATH/Partial.olean" Partial.lean
lean -DwarningAsError=true PartialMain.lean
lean -DwarningAsError=true CheckPartial.lean > "$LEAN_PATH/partial-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/partial-axioms.txt" Partial Partial 12
