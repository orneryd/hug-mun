#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Request.olean" Request.lean
lean -DwarningAsError=true RequestMain.lean
lean -DwarningAsError=true CheckRequest.lean > "$LEAN_PATH/request-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/request-axioms.txt" Request Request 8
