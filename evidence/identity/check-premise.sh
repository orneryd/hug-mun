#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Premise.olean" Premise.lean
lean -DwarningAsError=true PremiseMain.lean
lean -DwarningAsError=true CheckPremise.lean > "$LEAN_PATH/premise-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/premise-axioms.txt" Premise Premise 10
