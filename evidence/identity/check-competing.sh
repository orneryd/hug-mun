#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Competing.olean" Competing.lean
lean -DwarningAsError=true CompetingMain.lean
lean -DwarningAsError=true CheckCompeting.lean > "$LEAN_PATH/competing-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/competing-axioms.txt" Competing Competing 5
