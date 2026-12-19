#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/ClaimAgreement.olean" ClaimAgreement.lean
lean -DwarningAsError=true ClaimAgreementMain.lean
lean -DwarningAsError=true CheckClaimAgreement.lean > "$LEAN_PATH/claim-agreement.txt"
python3 check_proofs.py "$LEAN_PATH/claim-agreement.txt" ClaimAgreement ClaimAgreement 17
