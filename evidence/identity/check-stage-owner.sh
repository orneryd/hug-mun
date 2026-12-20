#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/StageOwner.olean" StageOwner.lean
lean -DwarningAsError=true StageOwnerMain.lean
lean -DwarningAsError=true CheckStageOwner.lean > "$LEAN_PATH/stage-owner.txt"
python3 check_proofs.py "$LEAN_PATH/stage-owner.txt" StageOwner StageOwner 8
