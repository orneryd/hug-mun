#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 GOWORK=off GOMAXPROCS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mode=${1:?beam, blend or reports}
shift
for path in "$@";do [[ "$path" == /* ]];done
cd "$(dirname "$0")"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/chain-gaps"
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD/../next-question:$PWD/../clarify:$PWD/../joint-evidence:$PYTHONPATH"
out=${3:?new output path}
mkdir "$out"
case "$mode" in
    beam)
        mkdir "$out/graph"
        ln -s "$4/graph/probe" "$out/graph/"
        ln -s "$4/actions" "$4/index.csv" "$4/inventory.csv" "$4/observations" "$out/"
        python3 gaps.py "$1" "$notes" "$4" "$out"
        cmp "$out/seal.csv" "$pub/seal.csv"
        python3 grade_gaps.py "$1" "$notes" "$2" "$out"
        ;;
    blend)
        pub="$pub/blend"
        ln -s "$4/inventory.csv" "$4/observations" "$out/"
        python3 blend.py "$1" "$notes" "$4" "$out"
        cmp "$out/seal.csv" "$pub/seal.csv"
        python3 grade_blend.py "$1" "$notes" "$2" "$out"
        ;;
    reports)
        python3 sightings.py collect "$notes" "$2" "$out"
        cmp "$out/lead-seal.csv" "$pub/lead-seal.csv"
        python3 sightings.py score "$notes" "$2" "$out"
        python3 withdraw.py "$1" "$notes" "$2" "$out"
        for f in leads lead-summary withdraw; do cmp "$out/$f.csv" "$pub/$f.csv"; done
        (cd ../../evidence/identity
        export LEAN_PATH="$out"
        lean -DwarningAsError=true -o "$out/AdvisoryVotes.olean" AdvisoryVotes.lean
        lean -DwarningAsError=true CheckAdvisoryVotes.lean > "$out/axioms.txt"
        python3 check_proofs.py "$out/axioms.txt" AdvisoryVotes AdvisoryVotes 5)
        ;;
    *) exit 2 ;;
esac
if [[ "$mode" != reports ]]; then
    for f in ordering-summary allocation comparison suite bound coverage ceiling numeric question-order; do
        cmp "$out/$f.csv" "$pub/$f.csv"
    done
fi
echo "$mode replay matched"
