#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean --version | grep 'version 4.23.0,'
lean -DwarningAsError=true -o "$LEAN_PATH/Roles.olean" -c "$LEAN_PATH/Roles.c" Roles.lean
lean -DwarningAsError=true -c "$LEAN_PATH/RolesMain.c" RolesMain.lean
lean -DwarningAsError=true CheckRoles.lean > "$LEAN_PATH/roles-axioms.txt"
leanc -O2 -o "$LEAN_PATH/roles" "$LEAN_PATH/Clocks.c" "$LEAN_PATH/Roles.c" "$LEAN_PATH/RolesMain.c"
python3 check_proofs.py "$LEAN_PATH/roles-axioms.txt" Roles Roles 10
