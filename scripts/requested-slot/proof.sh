#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute proof directory}
mkdir -p "$LEAN_PATH"
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/RequestedSlot.olean" RequestedSlot.lean
"${LEAN:-lean}" -DwarningAsError=true CheckRequestedSlot.lean > "$LEAN_PATH/axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axioms.txt" RequestedSlot RequestedSlot 9
