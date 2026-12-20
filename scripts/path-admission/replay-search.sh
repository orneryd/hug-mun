#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for arg in "$@"; do [[ "$arg" == /* ]];done
s=${1:?scratch}
saved=${2:?event-equivalence private directory}
budget=${3:?event-budget run}
out=${4:?new output}
cd "$(dirname "$0")"
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD:$PWD/../event-equivalence:$PWD/../beam-full:$PWD/../chain-gaps:$PWD/../next-question:$PWD/../clarify:$PWD/../joint-evidence:$PYTHONPATH"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/path-admission/reopen"
mkdir "$out"
ln -s "$saved/beam/inventory.csv" "$saved/beam/observations" "$out/"
python3 reopen.py select "$s" "$saved" "$notes" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 reopen.py score "$s" "$notes" "$budget" "$out"
python3 details.py score "$s" "$notes" "$out"
python3 details.py check "$out"
for f in comparisons details ordering-summary bound suite coverage allocation;do
    cmp "$out/$f.csv" "$pub/$f.csv"
done
echo "Second search matched"
python3 changes.py "$s" "$notes" "$out"
cmp "$out/changes.csv" "$pub/changes.csv"
