#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh check-endpoints.sh
lean -DwarningAsError=true -o "$LEAN_PATH/AssertionWalk.olean" AssertionWalk.lean
lean -DwarningAsError=true AssertionWalkMain.lean
lean -DwarningAsError=true CheckAssertionWalk.lean > "$LEAN_PATH/assertion-walk.txt"
python3 check_proofs.py "$LEAN_PATH/assertion-walk.txt" AssertionWalk AssertionWalk 12
