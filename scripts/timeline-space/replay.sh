#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch}
prior=${2:?preserve-paths run}
budget=${3:?event-budget run}
prev=${4:?evidence-gaps run}
out=${5:?fresh directory}
model=${6:-}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../timeline-space
export PYTHONPATH="$PWD:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/timeline-space"
python3 -m unittest test_space
python3 revision.py "$s" "$notes" "$prior" "$out"
cmp "$pub/revisions.csv" "$out/police/revisions.csv"
python3 route.py "$s" "$notes" "$prior/base" "$prev" "$out"
cmp "$out/offers-seal.csv" "$pub/offers-seal.csv"
for step in headers pack;do
    python3 layout.py "$step" "$s" "$notes" "$prior/base" "$out"
done
cmp "$out/seal.csv" "$pub/seal.csv"
python3 grade_space.py "$s" "$notes" "$budget" "$out"
if [[ -n "$model" ]];then
    python3 copy_line.py "$s" "$notes" "$out" "$model"
    python3 copy_line.py "$s" "$notes" "$out" "$model" short
fi
python3 audit.py "$s" "$notes" "$out"
for f in ordering-summary coverage comparisons bound changes-values routes costs allocation suite expansion; do
    cmp "$out/$f.csv" "$pub/$f.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/RetainedEvidence.olean" RetainedEvidence.lean
lean -DwarningAsError=true CheckRetainedEvidence.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" RetainedEvidence RetainedEvidence 5
