#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh check-axes.sh
lean -DwarningAsError=true -o "$LEAN_PATH/Grounded.olean" Grounded.lean
lean -DwarningAsError=true GroundedMain.lean
lean -DwarningAsError=true CheckGrounded.lean > "$LEAN_PATH/grounded-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/grounded-axioms.txt" Grounded Grounded 9
