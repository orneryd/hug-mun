#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/SpeechRole.olean" SpeechRole.lean
lean -DwarningAsError=true SpeechRoleMain.lean
lean -DwarningAsError=true CheckSpeechRole.lean > "$LEAN_PATH/speech-role.txt"
python3 check_proofs.py "$LEAN_PATH/speech-role.txt" SpeechRole SpeechRole 9
