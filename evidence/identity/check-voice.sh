#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/SourceVoice.olean" SourceVoice.lean
lean -DwarningAsError=true SourceVoiceMain.lean
lean -DwarningAsError=true CheckSourceVoice.lean > "$LEAN_PATH/voice.txt"
python3 check_proofs.py "$LEAN_PATH/voice.txt" SourceVoice SourceVoice 5
