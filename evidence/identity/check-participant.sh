#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Participant.olean" Participant.lean
lean -DwarningAsError=true ParticipantMain.lean
lean -DwarningAsError=true CheckParticipant.lean > "$LEAN_PATH/participant.txt"
python3 check_proofs.py "$LEAN_PATH/participant.txt" Participant Participant 9
