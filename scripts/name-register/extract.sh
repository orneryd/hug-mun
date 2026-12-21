#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$3/recognized"
children=()
for ((i=0;i<$4;i++)); do
    "$2" recognize.py "$1" ../../notes/ai-generated "$3" "$i" "$4" > "$3/ner-$i.log" 2>&1 &
    children+=($!)
done
rc=0
for pid in "${children[@]}"; do wait "$pid" || rc=1; done
exit "$rc"
