#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/NominalPlan.olean" NominalPlan.lean
lean -DwarningAsError=true NominalPlanMain.lean
lean -DwarningAsError=true CheckNominalPlan.lean > "$LEAN_PATH/nominal-plan.txt"
python3 check_proofs.py "$LEAN_PATH/nominal-plan.txt" NominalPlan NominalPlan 9
