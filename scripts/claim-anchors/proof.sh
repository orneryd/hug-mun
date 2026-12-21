#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute private proof output directory}
mkdir -p "$LEAN_PATH"
for module in ActionWindows ClaimAnchors; do
    lean -DwarningAsError=true -o "$LEAN_PATH/$module.olean" "$module.lean"
done
lean -DwarningAsError=true CheckClaimAnchors.lean > "$LEAN_PATH/axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axioms.txt" ClaimAnchors ClaimAnchors 6
