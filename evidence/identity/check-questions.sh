#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Questions.olean" -c "$LEAN_PATH/Questions.c" "$PWD/Questions.lean"
lean -DwarningAsError=true -c "$LEAN_PATH/QuestionsMain.c" QuestionsMain.lean
lean -DwarningAsError=true CheckQuestions.lean > "$LEAN_PATH/questions-axioms.txt"
leanc -O2 -o "$LEAN_PATH/questions" "$LEAN_PATH/Questions.c" "$LEAN_PATH/QuestionsMain.c"
python3 check_proofs.py "$LEAN_PATH/questions-axioms.txt" Questions Questions 12
