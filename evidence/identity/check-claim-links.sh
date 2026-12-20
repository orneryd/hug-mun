#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/ClaimLinks.olean" ClaimLinks.lean
lean -DwarningAsError=true ClaimLinksMain.lean
lean -DwarningAsError=true CheckClaimLinks.lean > "$LEAN_PATH/claim-links.txt"
python3 check_proofs.py "$LEAN_PATH/claim-links.txt" ClaimLinks ClaimLinks 9
lean -DwarningAsError=true -o "$LEAN_PATH/PlateWord.olean" PlateWord.lean
lean -DwarningAsError=true PlateWordMain.lean
lean -DwarningAsError=true CheckPlateWord.lean > "$LEAN_PATH/plate-word.txt"
python3 check_proofs.py "$LEAN_PATH/plate-word.txt" PlateWord PlateWord 2
