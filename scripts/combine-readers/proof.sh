#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../evidence/identity"
export LEAN_PATH=${1:?absolute proof directory}
mkdir -p "$LEAN_PATH"
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/CombineReaders.olean" CombineReaders.lean
"${LEAN:-lean}" -DwarningAsError=true CheckCombineReaders.lean >"$LEAN_PATH/axioms"
python3 check_proofs.py "$LEAN_PATH/axioms" CombineReaders CombineReaders 12
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/ReadingAgreement.olean" ReadingAgreement.lean
"${LEAN:-lean}" -DwarningAsError=true CheckReadingAgreement.lean >"$LEAN_PATH/reading-axioms"
python3 check_proofs.py "$LEAN_PATH/reading-axioms" ReadingAgreement ReadingAgreement 9
