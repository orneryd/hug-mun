#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
mode=${1:?beam or reports}
shift
s=${1:?scratch root}
prior=${2:?find-prior}
out=${3:?fresh output}
input=${4:?event-budget or claim-paths}
previous=${5:?revision-groups or report-bridge}
for path in "$@";do [[ "$path" == /* ]];done
cd "$(dirname "$0")"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/joint-evidence"
source ./paths.sh
mkdir "$out"
python3 -m unittest test_joint test_groups
case "$mode" in
beam)
    mkdir "$out/graph"
    ln -s "$previous/actions" "$previous/observations" "$previous/index.csv" "$previous/inventory.csv" "$out/"
    ln -s "$previous/graph/probe" "$out/graph/"
    python3 neighbors.py "$s" "$notes" "$previous" "$out"
    cmp "$out/seal.csv" "$pub/seal.csv"
    python3 score_joint.py "$s" "$notes" "$input" "$out"
    for name in allocation search paired-order comparison coverage suite numeric bound ordering-summary pool balanced by-length;do
        cmp "$out/$name.csv" "$pub/$name.csv"
    done
    ;;
reports)
    bash ../revision-groups/police.sh "$s" "$prior" "$input" "$previous" "$out/vehiclesRun"
    python3 rejoin.py "$s" "$notes" "$prior/native" "$out"
    python3 explain.py "$s" "$notes" "$out"
    for name in scenarios sensitivity cores explanations;do
        cmp "$out/$name.csv" "$pub/$name.csv"
    done
    bash review.sh "$prior" "$out" "$out/saved" "$pub/votes.csv" -race > "$out/saved.log"
    cmp "$pub/votes.csv" "$out/saved/review/results.csv"
    grep 'audit recovered' "$out/saved/review/db.log"
    (cd ../../evidence/identity
    export LEAN_PATH="$out"
    lean -DwarningAsError=true -o "$out/JointEvidence.olean" JointEvidence.lean
    lean -DwarningAsError=true CheckJointEvidence.lean > "$out/axioms.txt"
    python3 check_proofs.py "$out/axioms.txt" JointEvidence JointEvidence 10)
    ;;
*) exit 2 ;;
esac
echo "$mode replay matched"
