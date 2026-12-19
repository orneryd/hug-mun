#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Stages.olean" Stages.lean
lean -DwarningAsError=true StagesMain.lean
lean -DwarningAsError=true CheckStages.lean > "$LEAN_PATH/stages.txt"
python3 check_proofs.py "$LEAN_PATH/stages.txt" Stages Stages 8
