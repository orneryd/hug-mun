#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute proof directory}
mkdir -p "$LEAN_PATH"
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/EvidenceOwner.olean" EvidenceOwner.lean
"${LEAN:-lean}" -DwarningAsError=true CheckEvidenceOwner.lean >"$LEAN_PATH/axioms"
python3 check_proofs.py "$LEAN_PATH/axioms" EvidenceOwner EvidenceOwner 11
