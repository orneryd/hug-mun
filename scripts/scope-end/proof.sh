#!/bin/bash
set -eu
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=$1
mkdir -p "$LEAN_PATH"
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/ScopeEnd.olean" ScopeEnd.lean
"${LEAN:-lean}" -DwarningAsError=true CheckScopeEnd.lean > "$LEAN_PATH/axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axioms.txt" ScopeEnd ScopeEnd 8
"${LEAN:-lean}" -DwarningAsError=true --run ScopeEndMain.lean < "$2"
