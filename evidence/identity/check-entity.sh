#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Entity.olean" -c "$LEAN_PATH/Entity.c" Entity.lean
lean -DwarningAsError=true -c "$LEAN_PATH/EntityMain.c" EntityMain.lean
lean -DwarningAsError=true CheckEntity.lean > "$LEAN_PATH/entity-axioms.txt"
leanc -O2 -o "$LEAN_PATH/entity" "$LEAN_PATH/Entity.c" "$LEAN_PATH/EntityMain.c"
python3 check_proofs.py "$LEAN_PATH/entity-axioms.txt" Entity Entity 10
