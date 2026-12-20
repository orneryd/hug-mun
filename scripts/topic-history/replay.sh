#!/bin/bash
# Use absolute private paths. Frozen inputs and previous embedded probe required.
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch}
prior=${2:?preserve-paths run}
budget=${3:?event-budget run}
out=${4:?fresh output}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../topic-history
export PYTHONPATH="$PWD:$PWD/../which-clock:$PYTHONPATH"
pub="$notes/topic-history"
python3 build.py "$s" "$notes" "$prior/base" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 exchange.py "$s" "$notes" "$out" "$out/exchange"
cmp "$out/exchange/seal.csv" "$pub/exchange/seal.csv"
for sub in . exchange;do
    python3 evaluate_topics.py "$s" "$notes" "$budget" "$out/$sub"
    for table in ordering-summary comparisons allocation suite coverage bound quantities;do
        cmp "$out/$sub/$table.csv" "$pub/$sub/$table.csv"
    done
done
mkdir "$out/stress"
python3 reports_audit.py "$s" "$notes" "$prior" "$out"
python3 sensitivity.py "$s" "$notes" "$prior" "$out/stress"
python3 ledger.py "$s" "$notes" "$prior" "$out"
for table in search roles police-seal provenance police risk ledger stress/{,outside/}{conditional-seal,challenges};do
    cmp "$out/$table.csv" "$pub/$table.csv"
done
python3 reliance.py "$s" "$notes" "$prior" "$out"
cmp "$out/reliance.csv" "$pub/reliance.csv"
python3 -m unittest discover -s ../which-clock -p test_clocks.py
python3 -m unittest test_topics test_preservation test_gaps
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/ReportedClaim.olean" ReportedClaim.lean
lean -DwarningAsError=true CheckReportedClaim.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" ReportedClaim ReportedClaim 7
echo "Both sets of layouts and results reproduced."
