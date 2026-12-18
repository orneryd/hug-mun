#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Milestone.olean" Milestone.lean
lean -DwarningAsError=true MilestoneMain.lean
lean -DwarningAsError=true CheckMilestone.lean > "$LEAN_PATH/milestone-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/milestone-axioms.txt" Milestone Milestone 9
lean -DwarningAsError=true -o "$LEAN_PATH/Conditional.olean" Conditional.lean
lean -DwarningAsError=true ConditionalMain.lean
lean -DwarningAsError=true CheckConditional.lean > "$LEAN_PATH/conditional-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/conditional-axioms.txt" Conditional Conditional 5
