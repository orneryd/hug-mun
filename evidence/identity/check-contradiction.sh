#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Contradiction.olean" Contradiction.lean
lean -DwarningAsError=true ContradictionMain.lean
lean -DwarningAsError=true CheckContradiction.lean > "$LEAN_PATH/contradiction.txt"
python3 check_proofs.py "$LEAN_PATH/contradiction.txt" Contradiction Contradiction 8
