#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Reconstruct.olean" Reconstruct.lean
lean -DwarningAsError=true ReconstructMain.lean
lean -DwarningAsError=true CheckReconstruct.lean > "$LEAN_PATH/reconstruct.txt"
python3 check_proofs.py "$LEAN_PATH/reconstruct.txt" Reconstruct Reconstruct 9
