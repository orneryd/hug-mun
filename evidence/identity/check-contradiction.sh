#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Contradiction.olean" Contradiction.lean
lean -DwarningAsError=true ContradictionMain.lean
lean -DwarningAsError=true CheckContradiction.lean > "$LEAN_PATH/contradiction.txt"
python3 check_proofs.py "$LEAN_PATH/contradiction.txt" Contradiction Contradiction 8
lean -DwarningAsError=true -o "$LEAN_PATH/ReportChoice.olean" ReportChoice.lean
lean -DwarningAsError=true ReportChoiceMain.lean
lean -DwarningAsError=true CheckReportChoice.lean > "$LEAN_PATH/report-choice.txt"
python3 check_proofs.py "$LEAN_PATH/report-choice.txt" ReportChoice ReportChoice 4
