#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/SubjectLookup.olean" SubjectLookup.lean
lean -DwarningAsError=true CheckSubjectLookup.lean > "$LEAN_PATH/subject-lookup.txt"
python3 check_proofs.py "$LEAN_PATH/subject-lookup.txt" SubjectLookup SubjectLookup 7
