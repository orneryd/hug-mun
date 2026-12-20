#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Retention.olean" Retention.lean
lean -DwarningAsError=true RetentionMain.lean
lean -DwarningAsError=true CheckRetention.lean > "$LEAN_PATH/retention.txt"
python3 check_proofs.py "$LEAN_PATH/retention.txt" Retention Retention 3
