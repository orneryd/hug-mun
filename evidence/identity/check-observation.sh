#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh check-grounded.sh
lean -DwarningAsError=true -o "$LEAN_PATH/Observation.olean" Observation.lean
lean -DwarningAsError=true ObservationMain.lean
lean -DwarningAsError=true CheckObservation.lean > "$LEAN_PATH/observation-axioms.txt"
python3 check_proofs.py "$LEAN_PATH/observation-axioms.txt" Observation Observation 9
