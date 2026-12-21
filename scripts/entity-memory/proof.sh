#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute proof directory}
mkdir -p "$LEAN_PATH"
lean -DwarningAsError=true -o "$LEAN_PATH/EntityMemory.olean" EntityMemory.lean
lean -DwarningAsError=true CheckEntityMemory.lean > "$LEAN_PATH/axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axioms.txt" EntityMemory EntityMemory 6
