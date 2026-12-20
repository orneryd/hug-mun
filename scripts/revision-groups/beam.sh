#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
s=${1:?scratch root}
prior=${2:?find-prior run}
budget=${3:?event-budget run}
bridge=${4:?report-bridge run}
out=${5:?fresh output directory}
for x in "$@";do [[ "$x" == /* ]];done
cd "$(dirname "$0")"
code="$PWD"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/revision-groups"
export PYTHONPATH="$code/../report-bridge:$code/../action-index:$code/../source-space:$code/../measure-paths:$code/../missing-fields:$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$out" "$out/graph"
ln -s "$bridge/actions" "$bridge/observations" "$bridge/index.csv" "$bridge/inventory.csv" "$out/"
ln -s "$bridge/graph/probe" "$out/graph/"
python3 discussions.py "$s" "$notes" "$prior" "$bridge" "$out"
cmp "$out/winners.csv" "$pub/winners.csv"
python3 pages.py "$s" "$notes" "$bridge" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 score_groups.py "$s" "$notes" "$budget" "$out"
for name in allocation paired-order by-length search coverage suite numeric bound types ordering-summary contrasts;do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
echo 'Discussion replay matched.'
