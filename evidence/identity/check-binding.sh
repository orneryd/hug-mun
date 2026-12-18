#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Binding.olean" -c "$LEAN_PATH/Binding.c" Binding.lean
lean -DwarningAsError=true -c "$LEAN_PATH/BindingMain.c" BindingMain.lean
lean -DwarningAsError=true CheckBinding.lean > "$LEAN_PATH/binding-axioms.txt"
leanc -O2 -o "$LEAN_PATH/binding" "$LEAN_PATH/Binding.c" "$LEAN_PATH/BindingMain.c"
python3 check_proofs.py "$LEAN_PATH/binding-axioms.txt" Binding Binding 10
