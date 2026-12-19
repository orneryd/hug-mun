#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/AnswerGate.olean" AnswerGate.lean
lean -DwarningAsError=true AnswerGateMain.lean
lean -DwarningAsError=true CheckAnswerGate.lean > "$LEAN_PATH/answer-gate.txt"
python3 check_proofs.py "$LEAN_PATH/answer-gate.txt" AnswerGate AnswerGate 9
