#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 GOWORK=off GOMAXPROCS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mode=${1:?beam or reports}
shift
s=${1:?scratch}
prior=${2:?find-prior}
out=${3:?fresh output path}
input=${4:?event-budget or claim-paths}
previous=${5:?revision-groups or report-bridge}
for path in "$@"; do [[ "$path" == /* ]];done
cd "$(dirname "$0")"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/clarify"
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD/../joint-evidence:$PYTHONPATH"
mkdir "$out"
case "$mode" in
    beam)
        mkdir "$out/graph"
        ln -s "$previous/graph/probe" "$out/graph/"
        ln -s "$previous/inventory.csv" "$previous/observations" "$out/"
        python3 union_paths.py "$s" "$notes" "$previous" "$out"
        cmp "$out/seal.csv" "$pub/seal.csv"
        python3 compare.py beam "$s" "$notes" "$input" "$out"
        for file in allocation search comparison paired-order by-length ordering-summary coverage numeric bound suite;do
            cmp "$out/$file.csv" "$pub/$file.csv"
        done
        ;;
    reports)
        bash ../revision-groups/police.sh "$s" "$prior" "$input" "$previous" "$out/vehiclesRun"
        python3 cases.py "$s" "$notes" "$out"
        cmp "$out/request-seal.csv" "$pub/request-seal.csv"
        python3 followups.py "$s" "$notes" "$out"
        cmp "$out/identity-seal.csv" "$pub/identity-seal.csv"
        mkdir "$out/letters"
        cp "$pub/letters.csv" "$out/letters/votes.csv"
        cp "$pub/votes.csv" "$pub/vote-seal.csv" "$out/"
        python3 compare.py reports "$s" "$notes" "$prior" "$out"
        python3 positions.py "$out"
        python3 sensitivity.py "$s" "$notes" "$out"
        for file in rotation review review-change outcomes probes witnesses simulated;do
            cmp "$out/$file.csv" "$pub/$file.csv"
        done
        bash archive.sh "$prior" "$out"
        (cd ../../evidence/identity
        export LEAN_PATH="$out"
        lean -DwarningAsError=true -o "$out/ObservationChoice.olean" ObservationChoice.lean
        lean -DwarningAsError=true CheckObservationChoice.lean > "$out/axioms.txt"
        python3 check_proofs.py "$out/axioms.txt" ObservationChoice ObservationChoice 9)
        ;;
    *) exit 2 ;;
esac
echo "$mode replay matched"
