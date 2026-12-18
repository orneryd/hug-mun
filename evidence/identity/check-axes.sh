#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh check-epoch.sh
lean -DwarningAsError=true -o "$LEAN_PATH/Axes.olean" Axes.lean
lean -DwarningAsError=true AxesMain.lean
lean -DwarningAsError=true CheckAxes.lean > "$LEAN_PATH/axes-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axes-axioms.txt" Axes Axes 11
