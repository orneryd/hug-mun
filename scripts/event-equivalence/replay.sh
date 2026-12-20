#!/bin/bash
# Replay from the private model outputs, regenerating inputs and checking seals.
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for path in "$@";do [[ "$path" == /* ]];done
s=${1:?scratch}
pack=${2:?chain-gaps beam replay}
reports=${3:?clarify reports replay}
saved=${4:?private run}
out=${5:?fresh output}
cd "$(dirname "$0")"
source ../joint-evidence/paths.sh
export PYTHONPATH="$PWD:$PWD/../beam-full:$PWD/../chain-gaps:$PWD/../next-question:$PWD/../clarify:$PWD/../joint-evidence:$PYTHONPATH"
notes="$(cd ../.. && pwd)/notes/ai-generated"
pub="$notes/event-equivalence"
mkdir "$out"
ln -s "$reports" "$out/reports"
mkdir "$out"/{police,history,ground}
python3 pairs.py history "$s" "$out/history"
python3 pairs.py reports "$notes" "$reports" "$out/police"
python3 shortlist.py "$s" "$notes" "$pack" "$out/ground"
for part in history police ground;do
    cmp "$out/$part/inputs.csv" "$pub/$part/inputs.csv"
    cp "$saved/$part"/{votes,cosine,frames}.json "$out/$part/"
    python3 rules.py "$notes" "$out/$part" "$part"
    cmp "$out/$part/seal.csv" "$pub/$part/seal.csv"
done
python3 sight.py run "$s" "$notes" "$out"
cp "$pub/police/paths.csv" "$out/police/"
python3 sight.py grade "$notes" "$out"
python3 chain.py "$s" "$notes" "$out"
python3 coverage_check.py predict "$notes" "$out"
cp "$pub/choice-seal.csv" "$out/"
python3 equivalence_score.py "$s" "$notes" "$out"
python3 rank.py "$s" "$notes" "$out"
python3 support.py "$s" "$notes" "$out"
python3 coverage_check.py evaluate "$s" "$notes" "$pack" "$out"
mkdir "$out/lines"
python3 line_inputs.py "$s" "$notes" "$out"
cmp "$out/lines/inputs.csv" "$pub/lines/inputs.csv"
cp "$saved/lines/vectors.npy" "$out/lines/"
cp "$pub/models.csv" "$out/"
python3 -c 'from identity_slots_dates import verify;from pathlib import Path;import sys;verify(Path(sys.argv[1]),Path(sys.argv[2]),"models.csv","event-equivalence")' "$notes" "$out"
python3 four.py run "$s" "$notes" "$pack" "$out"
cmp "$out/four-seal.csv" "$pub/four-seal.csv"
python3 four.py grade "$s" "$notes" "$pack" "$out"
cmp "$out/four-detail.csv" "$pub/four-detail.csv"
cmp "$out/four.csv" "$pub/four.csv"
for f in agreement by-question rank support routing sightings chains chain-counts coverage retrieval; do
    cmp "$pub/$f.csv" "$out/$f.csv"
done
(cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/SightingAgreement.olean" SightingAgreement.lean
lean -DwarningAsError=true CheckSightingAgreement.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" SightingAgreement SightingAgreement 6)
echo 'Event comparisons matched'
