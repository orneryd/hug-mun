#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Property.olean" -c "$LEAN_PATH/Property.c" Property.lean
lean -DwarningAsError=true -c "$LEAN_PATH/PropertyMain.c" PropertyMain.lean
lean -DwarningAsError=true CheckProperty.lean > "$LEAN_PATH/property-axioms.txt"
leanc -O2 -o "$LEAN_PATH/property" "$LEAN_PATH/Property.c" "$LEAN_PATH/PropertyMain.c"
python3 check_proofs.py "$LEAN_PATH/property-axioms.txt" Property Property 9
