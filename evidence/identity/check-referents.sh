#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Referents.olean" Referents.lean
lean -DwarningAsError=true ReferentsMain.lean
lean -DwarningAsError=true CheckReferents.lean > "$LEAN_PATH/referents-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/referents-axioms.txt" Referents Referents 13
