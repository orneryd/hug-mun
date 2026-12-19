#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/FactTimes.olean" FactTimes.lean
lean -DwarningAsError=true FactTimesMain.lean
lean -DwarningAsError=true CheckFactTimes.lean > "$LEAN_PATH/fact-times.txt"
python3 check_proofs.py "$LEAN_PATH/fact-times.txt" FactTimes FactTimes 8
