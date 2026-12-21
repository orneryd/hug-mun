#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute proof directory}
mkdir -p "$LEAN_PATH"
for mod in FieldCover EventWitness; do
  "${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/$mod.olean" "$mod.lean"
done
"${LEAN:-lean}" -DwarningAsError=true CheckEventWitness.lean >"$LEAN_PATH/axioms"
python3 check_proofs.py "$LEAN_PATH/axioms" EventWitness EventWitness 16
