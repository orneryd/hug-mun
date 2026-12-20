#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/AssertionChoice.olean" AssertionChoice.lean
lean -DwarningAsError=true AssertionChoiceMain.lean
lean -DwarningAsError=true CheckAssertionChoice.lean > "$LEAN_PATH/assertion-choice.txt"
python3 check_proofs.py "$LEAN_PATH/assertion-choice.txt" AssertionChoice AssertionChoice 5
