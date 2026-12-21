#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1" -m unittest test_paths
bash ../speaker-paths/check.sh "$1" "$2/speaker"
cd ../../evidence/identity
export LEAN_PATH=${2:?absolute proof directory}
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/ReplyPaths.olean" ReplyPaths.lean
"${LEAN:-lean}" -DwarningAsError=true CheckReplyPaths.lean > "$LEAN_PATH/axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axioms.txt" ReplyPaths ReplyPaths 5
