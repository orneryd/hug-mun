#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/QualifierScope.olean" QualifierScope.lean
lean -DwarningAsError=true QualifierScopeMain.lean
lean -DwarningAsError=true CheckQualifierScope.lean > "$LEAN_PATH/qualifier-scope.txt"
python3 check_proofs.py "$LEAN_PATH/qualifier-scope.txt" QualifierScope QualifierScope 9
