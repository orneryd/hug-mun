#!/bin/bash
# Supply absolute private paths. The previous two study runs provide pinned inputs.
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch}
prior=${2:?preserve-paths run}
last=${3:?topic-history run}
root=${4:?public data directory}
out=${5:?fresh output directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../document-evidence
export PYTHONPATH="$PWD:$PWD/../which-clock:$PYTHONPATH:$PWD/../beam-m3"
pub="$notes/document-evidence"
python3 -m unittest test_documents
python3 losses.py "$s" "$notes" "$out"
cmp "$out/losses.csv" "$pub/losses.csv"
python3 index_docs.py "$s" "$notes" "$root" "$prior" "$out/live"
cmp "$out/live/results-seal.csv" "$pub/results-seal.csv"
python3 score_docs.py "$s" "$notes" "$root" "$last" "$out"
for name in retrieval paired overlap; do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
mkdir "$out/police"
python3 ../topic-history/reports_audit.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/police.csv" "$notes/topic-history/police.csv"
