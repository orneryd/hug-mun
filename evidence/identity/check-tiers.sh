#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Tiers.olean" -c "$LEAN_PATH/Tiers.c" Tiers.lean
lean -DwarningAsError=true -c "$LEAN_PATH/TiersMain.c" TiersMain.lean
lean -DwarningAsError=true CheckTiers.lean > "$LEAN_PATH/tiers-axioms.txt"
leanc -O2 -o "$LEAN_PATH/tiers" "$LEAN_PATH/Promotion.c" "$LEAN_PATH/Tiers.c" "$LEAN_PATH/TiersMain.c"
python3 check_proofs.py "$LEAN_PATH/tiers-axioms.txt" Tiers Tiers 5
