#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/OriginIntersection.olean" OriginIntersection.lean
lean -DwarningAsError=true OriginIntersectionMain.lean
lean -DwarningAsError=true CheckOriginIntersection.lean > "$LEAN_PATH/origin-intersection.txt"
python3 check_proofs.py "$LEAN_PATH/origin-intersection.txt" OriginIntersection OriginIntersection 11
