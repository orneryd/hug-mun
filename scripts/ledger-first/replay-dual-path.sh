#!/bin/bash
# Rebuild the baseline in a private scratch directory, then the new comparison.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-dual-evidence"
s=${SCRATCH_ROOT:?absolute private data directory}
lab=${1:?new output directory}
db=${2:?NornicDB checkout}
bash "$d/replay-choice.sh" "$lab" "$db"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=2
python3 -m unittest test_dual_path
(cd "$lab" && python3 "$d/dual_path.py" graph "$s" "$notes" "$lab")
cp "$study/choices.csv" "$lab/"
python3 "$d/dual_path.py" seal "$s" "$notes" "$lab"
cmp "$study/seal.csv" "$lab/seal.csv"
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/DualEvidence.olean" DualEvidence.lean
    lean -DwarningAsError=true CheckDualEvidence.lean > "$LEAN_PATH/dual.txt"
    python3 check_proofs.py "$LEAN_PATH/dual.txt" DualEvidence DualEvidence 3
    lean -DwarningAsError=true --run DualEvidenceMain.lean <"$lab/rankings.json"
    lean --run AssertionChoiceMain.lean <"$lab/batch.json" >"$lab/lean.json"
)
python3 "$d/dual_score.py" "$s" "$notes" "$lab"
python3 "$d/dual_pack.py" "$s" "$notes" "$lab"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
