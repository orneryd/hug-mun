#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh check-subject-lookup.sh
lean -DwarningAsError=true -o "$LEAN_PATH/SharedFrame.olean" SharedFrame.lean
lean -DwarningAsError=true SharedFrameMain.lean
lean -DwarningAsError=true CheckSharedFrame.lean > "$LEAN_PATH/shared-frame.txt"
python3 check_proofs.py "$LEAN_PATH/shared-frame.txt" SharedFrame SharedFrame 10
lean -DwarningAsError=true -o "$LEAN_PATH/DatePrecision.olean" DatePrecision.lean
lean -DwarningAsError=true CheckDatePrecision.lean > "$LEAN_PATH/date-precision.txt"
python3 check_proofs.py "$LEAN_PATH/date-precision.txt" DatePrecision DatePrecision 10
