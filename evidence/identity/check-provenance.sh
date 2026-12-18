#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/Provenance.olean" Provenance.lean
lean -DwarningAsError=true ProvenanceMain.lean
lean -DwarningAsError=true CheckProvenance.lean > "$LEAN_PATH/provenance.txt"
python3 check_proofs.py "$LEAN_PATH/provenance.txt" Provenance Provenance 8
