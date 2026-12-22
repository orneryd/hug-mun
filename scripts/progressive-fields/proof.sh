#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute proof directory}
mkdir -p "$LEAN_PATH"
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/ProgressiveFields.olean" ProgressiveFields.lean
"${LEAN:-lean}" -DwarningAsError=true CheckProgressiveFields.lean >"$LEAN_PATH/axioms"
python3 check_proofs.py "$LEAN_PATH/axioms" ProgressiveFields ProgressiveFields 10
