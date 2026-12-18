#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/PairGate.olean" PairGate.lean
lean -DwarningAsError=true PairGateMain.lean
lean -DwarningAsError=true CheckPairGate.lean > "$LEAN_PATH/pairgate-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/pairgate-axioms.txt" PairGate PairGate 10
