#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/EventEvidence.olean" EventEvidence.lean
lean -DwarningAsError=true EventEvidenceMain.lean
lean -DwarningAsError=true CheckEventEvidence.lean > "$LEAN_PATH/event-evidence.txt"
python3 check_proofs.py "$LEAN_PATH/event-evidence.txt" EventEvidence EventEvidence 7
