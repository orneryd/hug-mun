#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/QueryIntent.olean" QueryIntent.lean
lean -DwarningAsError=true QueryIntentMain.lean
lean -DwarningAsError=true CheckQueryIntent.lean > "$LEAN_PATH/query-intent.txt"
python3 check_proofs.py "$LEAN_PATH/query-intent.txt" QueryIntent QueryIntent 5
