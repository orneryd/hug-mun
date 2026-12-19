#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/JointTime.olean" JointTime.lean
lean -DwarningAsError=true JointTimeMain.lean
lean -DwarningAsError=true CheckJointTime.lean > "$LEAN_PATH/joint-time.txt"
python3 check_proofs.py "$LEAN_PATH/joint-time.txt" JointTime JointTime 7
