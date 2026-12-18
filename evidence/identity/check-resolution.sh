#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Resolution.olean" -c "$LEAN_PATH/Resolution.c" Resolution.lean
lean -DwarningAsError=true -c "$LEAN_PATH/ResolutionMain.c" ResolutionMain.lean
lean -DwarningAsError=true CheckResolution.lean > "$LEAN_PATH/resolution-axioms.txt"
leanc -O2 -o "$LEAN_PATH/resolution" "$LEAN_PATH/Resolution.c" "$LEAN_PATH/ResolutionMain.c"
python3 check_proofs.py "$LEAN_PATH/resolution-axioms.txt" Resolution Resolution 10
