#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep "version 4.23.0,"
lean -DwarningAsError=true -o "$LEAN_PATH/Quantity.olean" Quantity.lean
lean -DwarningAsError=true QuantityMain.lean
lean -DwarningAsError=true CheckQuantity.lean > "$LEAN_PATH/quantity-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/quantity-axioms.txt" Quantity Quantity 10
