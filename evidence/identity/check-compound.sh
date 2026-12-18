#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Compound.olean" Compound.lean
lean -DwarningAsError=true CompoundMain.lean
lean -DwarningAsError=true CheckCompound.lean > "$LEAN_PATH/compound.txt"
python3 check_proofs.py "$LEAN_PATH/compound.txt" Compound Compound 7
