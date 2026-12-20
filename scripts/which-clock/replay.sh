#!/bin/bash
# Private caches are arguments. Never copy the generated review cards to Git.
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch}
prior=${2:?preserve-paths run}
saved=${3:?event-equivalence run}
out=${4:?fresh private directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../which-clock
export PYTHONPATH="$PWD:$PYTHONPATH"
pub="$notes/which-clock"
python3 clock_audit.py "$s" "$prior" "$notes" "$out"
python3 incident.py "$s" "$prior" "$notes" "$out"
python3 review.py "$notes" "$out"
python3 graph.py "$s" "$prior" "$notes" "$out"
python3 settle.py "$s" "$prior" "$notes" "$out"
for name in locate anchor;do
    python3 "$name.py" "$s" "$prior" "$notes" "$saved" "$out"
done
for name in seal counts axes review incident joint readings necessary pred-seal localization anchor-seal anchors versus;do
    cmp "$pub/$name.csv" "$out/$name.csv"
done
python3 -m unittest test_clocks test_preservation test_equivalence test_gaps
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/WhichClock.olean" WhichClock.lean
lean -DwarningAsError=true CheckWhichClock.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" WhichClock WhichClock 7
