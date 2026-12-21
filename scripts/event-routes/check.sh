#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1" -m unittest test_routes test_review test_delivery test_delta test_links test_topics test_stop test_cursor test_reply test_spans
cd ../../evidence/identity
export LEAN_PATH=${2:?absolute proof directory}
mkdir -p "$LEAN_PATH"
"${LEAN:-lean}" -DwarningAsError=true -o "$LEAN_PATH/EventRoutes.olean" EventRoutes.lean
"${LEAN:-lean}" -DwarningAsError=true CheckEventRoutes.lean > "$LEAN_PATH/axioms.txt"
python3 check_proofs.py "$LEAN_PATH/axioms.txt" EventRoutes EventRoutes 6
