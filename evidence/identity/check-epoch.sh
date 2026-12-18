#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/EpochGate.olean" EpochGate.lean
lean -DwarningAsError=true EpochMain.lean
lean -DwarningAsError=true CheckEpochGate.lean > "$LEAN_PATH/epoch-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/epoch-axioms.txt" EpochGate EpochGate 14
lean -DwarningAsError=true -o "$LEAN_PATH/Bridge.olean" Bridge.lean
lean -DwarningAsError=true BridgeMain.lean
lean -DwarningAsError=true CheckBridge.lean > "$LEAN_PATH/bridge-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/bridge-axioms.txt" Bridge Bridge 5
