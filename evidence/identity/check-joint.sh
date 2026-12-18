#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Joint.olean" Joint.lean
lean -DwarningAsError=true JointMain.lean
lean -DwarningAsError=true CheckJoint.lean > "$LEAN_PATH/joint-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/joint-axioms.txt" Joint Joint 12
