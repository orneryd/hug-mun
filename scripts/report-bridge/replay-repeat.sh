#!/bin/bash
# Input is the completed report-bridge replay with sealed BEAM and fictional outputs.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch root}
budget=${2:?event-budget run}
parent=${3:?report-bridge run}
for x in "$@";do [[ "$x" == /* ]];done
cd "$(dirname "$0")"
code="$PWD"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/report-bridge/repeat"
export PYTHONPATH="$code/../action-index:$code/../source-space:$code/../measure-paths:$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
out="$parent/repeat"
mkdir "$out"
ln -s "$parent/observations" "$parent/inventory.csv" "$parent/runs.csv" "$out/"
python3 repeat.py "$s" "$notes" "$parent"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 score_repeat.py "$s" "$notes" "$budget" "$out"
python3 literal.py "$s" "$notes" "$out"
for name in allocation paired-order by-length coverage suite numeric bound types ordering-summary contrasts fiction literal changes-only;do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
echo 'Reference layout replay matched.'
