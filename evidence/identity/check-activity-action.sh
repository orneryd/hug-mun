#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/ActivityAction.olean" ActivityAction.lean
lean -DwarningAsError=true ActivityActionMain.lean
lean -DwarningAsError=true CheckActivityAction.lean > "$LEAN_PATH/activity-action.txt"
python3 check_proofs.py "$LEAN_PATH/activity-action.txt" ActivityAction ActivityAction 9
