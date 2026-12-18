#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Intersection.olean" -c "$LEAN_PATH/Intersection.c" Intersection.lean
lean -DwarningAsError=true -c "$LEAN_PATH/IntersectionMain.c" IntersectionMain.lean
lean -DwarningAsError=true CheckIntersection.lean > "$LEAN_PATH/intersection-axioms.txt"
leanc -O2 -o "$LEAN_PATH/intersection" "$LEAN_PATH/Intersection.c" "$LEAN_PATH/IntersectionMain.c"
python3 check_proofs.py "$LEAN_PATH/intersection-axioms.txt" Intersection Intersection 13
