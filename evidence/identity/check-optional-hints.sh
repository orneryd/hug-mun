#!/bin/sh
set -eu
sh "$(dirname "$0")/check-date-attachment.sh"
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/OptionalHints.olean" OptionalHints.lean
lean -DwarningAsError=true OptionalHintsMain.lean
lean -DwarningAsError=true CheckOptionalHints.lean > "$LEAN_PATH/optional-hints.txt"
python3 check_proofs.py "$LEAN_PATH/optional-hints.txt" OptionalHints OptionalHints 11
