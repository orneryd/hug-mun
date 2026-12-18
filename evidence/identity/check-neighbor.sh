#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Neighbor.olean" Neighbor.lean
lean -DwarningAsError=true NeighborMain.lean
lean -DwarningAsError=true CheckNeighbor.lean > "$LEAN_PATH/neighbor-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/neighbor-axioms.txt" Neighbor Neighbor 7
