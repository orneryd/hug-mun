#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/ScheduleRevision.olean" ScheduleRevision.lean
lean -DwarningAsError=true ScheduleRevisionMain.lean
lean -DwarningAsError=true CheckScheduleRevision.lean > "$LEAN_PATH/schedule-revision.txt"
python3 check_proofs.py "$LEAN_PATH/schedule-revision.txt" ScheduleRevision ScheduleRevision 10
