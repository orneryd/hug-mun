#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/EventOrigin.olean" EventOrigin.lean
lean -DwarningAsError=true EventOriginMain.lean
lean -DwarningAsError=true CheckEventOrigin.lean > "$LEAN_PATH/event-origin.txt"
python3 check_proofs.py "$LEAN_PATH/event-origin.txt" EventOrigin EventOrigin 2
