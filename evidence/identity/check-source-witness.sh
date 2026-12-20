#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Use a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/SourceWitness.olean" SourceWitness.lean
lean -DwarningAsError=true SourceWitnessMain.lean
lean -DwarningAsError=true CheckSourceWitness.lean > "$LEAN_PATH/source-witness.txt"
python3 check_proofs.py "$LEAN_PATH/source-witness.txt" SourceWitness SourceWitness 5
