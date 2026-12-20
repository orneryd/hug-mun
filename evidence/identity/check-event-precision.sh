#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/EventPrecision.olean" EventPrecision.lean
lean -DwarningAsError=true EventPrecisionMain.lean
lean -DwarningAsError=true CheckEventPrecision.lean > "$LEAN_PATH/event-precision.txt"
python3 check_proofs.py "$LEAN_PATH/event-precision.txt" EventPrecision EventPrecision 10
