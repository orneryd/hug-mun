#!/bin/bash
# Local replay from private artifacts, absolute paths only.
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 GOWORK=off OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for arg in "$@"; do [[ "$arg" == /* ]];done
s=${1:?scratch}
find_run=${2:?find-prior directory}
saved=${3:?event-equivalence private directory}
out=${4:?fresh directory}
cd "$(dirname "$0")"
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD:$PWD/../event-equivalence:$PWD/../beam-full:$PWD/../chain-gaps:$PWD/../next-question:$PWD/../clarify:$PWD/../joint-evidence:$PYTHONPATH"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/path-admission"
mkdir "$out"
python3 -m unittest test_admission test_equivalence test_gaps test_requests test_clarify test_groups test_joint
bash build.sh "$find_run" "$out"
python3 intake.py prepare "$s" "$notes" "$saved" "$out"
cmp "$out/intake-seal.csv" "$pub/intake-seal.csv"
python3 intake.py forced "$notes" "$out"
python3 intake.py replay "$notes" "$out"
cmp "$out/forced.csv" "$pub/forced.csv"
cmp "$out/replay.csv" "$pub/fresh.csv"
cmp "$out/reviews.csv" "$pub/reviews.csv"
python3 align.py select "$saved" "$notes" "$out"
cmp "$out/alignment-seal.csv" "$pub/alignment-seal.csv"
python3 align.py grade "$s" "$saved" "$notes" "$out"
python3 specific.py run "$s" "$saved" "$notes" "$out"
cmp "$out/specific-seal.csv" "$pub/specific-seal.csv"
python3 specific.py grade "$s" "$saved" "$notes" "$out"
for f in lines alignment specific specific-lines; do cmp "$out/$f.csv" "$pub/$f.csv"; done
(cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/PathAdmission.olean" PathAdmission.lean
lean -DwarningAsError=true CheckPathAdmission.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" PathAdmission PathAdmission 7)
echo 'Path admission, citation comparisons and seven Lean checks matched'
