#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 GOWORK=off GOMAXPROCS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mode=${1:?beam or reports}
shift
for path in "$@"; do [[ "$path" == /* ]];done
cd "$(dirname "$0")"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/next-question"
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD/../clarify:$PWD/../joint-evidence:$PYTHONPATH"
out=${3:?fresh output}
mkdir "$out"
case "$mode" in
    beam)
        mkdir "$out/graph"
        ln -s "$4/graph/probe" "$out/graph/"
        ln -s "$4/actions" "$4/index.csv" "$4/inventory.csv" "$4/observations" "$out/"
        python3 split.py "$1" "$notes" "$5" "$out"
        cmp "$out/seal.csv" "$pub/seal.csv"
        python3 results.py "$1" "$notes" "$2" "$out"
        for file in allocation search comparison paired-order by-length ordering-summary coverage numeric bound suite;do
            cmp "$out/$file.csv" "$pub/$file.csv"
        done
        ;;
    reports)
        python3 questions.py "$notes" "$2" "$1/native" "$out"
        cmp "$out/task-seal.csv" "$pub/task-seal.csv"
        cp "$pub/wording.csv" "$out/"
        cp "$pub/cross.json" "$out/"
        python3 wording.py "$out"
        python3 ablate.py "$notes" "$out"
        for file in decisions questions delivered interference;do
            cmp "$out/$file.csv" "$pub/$file.csv"
        done
        (cd ../../evidence/identity
        export LEAN_PATH="$out"
        lean -DwarningAsError=true -o "$out/FieldRequests.olean" FieldRequests.lean
        lean -DwarningAsError=true CheckFieldRequests.lean > "$out/axioms.txt"
        python3 check_proofs.py "$out/axioms.txt" FieldRequests FieldRequests 6)
        ;;
    *) exit 2 ;;
esac
echo "$mode replay matched"
