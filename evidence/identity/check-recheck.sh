#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Recheck.olean" Recheck.lean
lean -DwarningAsError=true RecheckMain.lean
lean -DwarningAsError=true CheckRecheck.lean > "$LEAN_PATH/recheck.txt"
python3 check_proofs.py "$LEAN_PATH/recheck.txt" Recheck Recheck 6
