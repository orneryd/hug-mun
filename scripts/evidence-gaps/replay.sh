#!/bin/bash
# Reuse sealed input snapshots and the prior isolated NornicDB probes.
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch}
prior=${2:?preserve-paths run}
budget=${3:?event-budget run}
out=${4:?new absolute path}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../evidence-gaps
export PYTHONPATH="$PWD:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/evidence-gaps"
python3 -m unittest test_gaps_policy
python3 acquire.py "$s" "$notes" "$prior/base" "$out"
cmp "$pub/seal.csv" "$out/seal.csv"
python3 evaluate.py "$s" "$notes" "$budget" "$out"
python3 funnel.py "$s" "$notes" "$prior/base" "$out"
python3 pools.py "$s" "$notes" "$out"
for f in pool-seal pools intervals allocation coverage comparisons ordering-summary suite bound quantities search funnel;do
    cmp "$pub/$f.csv" "$out/$f.csv"
done
python3 questions.py "$s" "$notes" "$prior" "$out/police"
python3 possibilities.py "$s" "$notes" "$prior" "$out/police"
for f in requests branches joined/police joined/police-seal; do
    cmp "$pub/${f##*/}.csv" "$out/police/$f.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/GapQuestions.olean" GapQuestions.lean
lean -DwarningAsError=true CheckGapQuestions.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" GapQuestions GapQuestions 5
