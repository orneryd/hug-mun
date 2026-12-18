#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Promotion.olean" -c "$LEAN_PATH/Promotion.c" Promotion.lean
lean -DwarningAsError=true -c "$LEAN_PATH/PromotionMain.c" PromotionMain.lean
lean -DwarningAsError=true CheckPromotion.lean > "$LEAN_PATH/promotion-axioms.txt"
leanc -O2 -o "$LEAN_PATH/promotion" "$LEAN_PATH/Promotion.c" "$LEAN_PATH/PromotionMain.c"
python3 check_proofs.py "$LEAN_PATH/promotion-axioms.txt" Promotion Promotion 16
