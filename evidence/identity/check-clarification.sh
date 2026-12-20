#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Clarification.olean" Clarification.lean
lean -DwarningAsError=true ClarificationMain.lean
lean -DwarningAsError=true ClarificationGroupsMain.lean
lean -DwarningAsError=true CheckClarification.lean > "$LEAN_PATH/clarification.txt"
python3 check_proofs.py "$LEAN_PATH/clarification.txt" Clarification Clarification 14
