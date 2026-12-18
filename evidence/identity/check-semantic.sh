#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
sh check-premise.sh
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Semantic.olean" Semantic.lean
lean -DwarningAsError=true SemanticMain.lean
lean -DwarningAsError=true CheckSemantic.lean > "$LEAN_PATH/semantic-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/semantic-axioms.txt" Semantic Semantic 8
