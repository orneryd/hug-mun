#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh check-referents.sh
lean -DwarningAsError=true -o "$LEAN_PATH/HistoryGate.olean" HistoryGate.lean
lean -DwarningAsError=true HistoryGateMain.lean
lean -DwarningAsError=true CheckHistoryGate.lean > "$LEAN_PATH/history-gate.txt"
python3 check_proofs.py "$LEAN_PATH/history-gate.txt" HistoryGate HistoryGate 8
