#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Qualified.olean" Qualified.lean
lean -DwarningAsError=true QualifiedMain.lean
lean -DwarningAsError=true CheckQualified.lean > "$LEAN_PATH/qualified.txt"
python3 check_proofs.py "$LEAN_PATH/qualified.txt" Qualified Qualified 9
