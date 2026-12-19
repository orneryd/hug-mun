#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/TimeRole.olean" TimeRole.lean
lean -DwarningAsError=true TimeRoleMain.lean
lean -DwarningAsError=true CheckTimeRole.lean > "$LEAN_PATH/time-role.txt"
python3 check_proofs.py "$LEAN_PATH/time-role.txt" TimeRole TimeRole 10
