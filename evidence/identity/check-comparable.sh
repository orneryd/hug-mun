#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Comparable.olean" Comparable.lean
lean -DwarningAsError=true ComparableMain.lean
lean -DwarningAsError=true CheckComparable.lean > "$LEAN_PATH/comparable.txt"
python3 check_proofs.py "$LEAN_PATH/comparable.txt" Comparable ComparableIdentity 8
