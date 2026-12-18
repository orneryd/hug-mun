#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Lead.olean" Lead.lean
lean -DwarningAsError=true LeadMain.lean
lean -DwarningAsError=true CheckLead.lean > "$LEAN_PATH/lead-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/lead-axioms.txt" Lead Lead 4
