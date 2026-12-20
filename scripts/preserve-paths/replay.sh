#!/bin/bash
# Replay with frozen upstream results. All paths must be absolute.
set -euo pipefail
umask 077
unset OPENAI_API_KEY PYTHONOPTIMIZE ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for arg in "$@";do [[ "$arg" == /* ]];done
s=${1:?scratch}
saved=${2:?event-equivalence}
prior=${3:?path-admission reopen}
budget=${4:?event-budget}
base=${5:?captured ranking directory}
reports=${6:?clarify reports}
out=${7:?fresh output directory}
cd "$(dirname "$0")"
source ./environment.sh
mkdir "$out"
ln -s "$base" "$out/base"
ln -s "$reports" "$out/reports"
python3 reports.py prepare "$s" "$notes" "$out"
python3 reports.py grade "$notes" "$out"
for file in choices stress deletion;do cmp "$out/$file.csv" "$study/$file.csv";done
(cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/PreserveEvidence.olean" PreserveEvidence.lean
lean -DwarningAsError=true CheckPreserveEvidence.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" PreserveEvidence PreserveEvidence 6)
mkdir "$out/minimal" "$out/retry"
ln -s "$base" "$out/retry/base"
ln -s "$base" "$out/minimal/base"
for folder in . minimal retry;do
    dest="$out/$folder"
    ln -s "$base"/{inventory.csv,observations} "$dest/"
    python3 protect.py "$s" "$saved" "$prior" "$notes" "$dest"
    cmp "$dest/seal.csv" "$study/$folder/seal.csv"
    python3 assess.py details "$s" "$notes" "$dest"
    python3 assess.py score "$s" "$notes" "$budget" "$dest"
    python3 assess.py check "$dest"
    for file in ordering-summary timelines comparisons quantities coverage allocation bound suite;do
        cmp "$dest/$file.csv" "$study/$folder/$file.csv"
    done
    echo "$folder matched"
done
python3 audit.py "$s" "$saved" "$notes" "$out"
for file in ceilings fallback integrity pool shortfalls;do cmp "$out/$file.csv" "$study/$file.csv";done
python3 -m unittest test_preservation
echo "Preservation checks matched"
