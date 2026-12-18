#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Endpoints.olean" Endpoints.lean
lean -DwarningAsError=true EndpointsMain.lean
lean -DwarningAsError=true CheckEndpoints.lean > "$LEAN_PATH/endpoints-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/endpoints-axioms.txt" Endpoints Endpoints 9
