#!/bin/bash
# Private inputs only. Build the two probes together via the find-prior replay.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
old=${2:?find-prior output}
previous=${3:?claim-paths output}
out=${4:?fresh output path}
[[ "$s" == /* && "$old" == /* && "$previous" == /* && "$out" == /* ]]
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/event-budget"
mkdir "$out"
ln -s "$old/probe" "$out/probe"
ln -s "$old/native" "$out/native"
cd "$code"
export PYTHONPATH="$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
python3 -m unittest test_reserve
bash ../statement-rank/replay.sh "$s" "$old" "$previous" "$out/control" police
python3 vehicle_budget.py "$s" "$notes" "$out"
cmp "$pub/police.csv" "$out/police.csv"
python3 reserve.py "$s" "$notes" "$out"
cmp "$pub/seal.csv" "$out/seal.csv"
python3 sequence_score.py "$s" "$notes" "$out" "$pub"
python3 supplement_score.py "$s" "$pub" "$out"
python3 ceiling.py "$s" "$notes" "$out"
python3 limits.py "$s" "$out"
python3 neighbors.py "$s" "$pub" "$out"
for name in summary differences allocation traversal suite coverage diagnosis limits pool-totals pool-audit ordering sequence boundaries joined visible-pairs; do
    cmp "$pub/$name.csv" "$out/$name.csv"
done
cd "$root/evidence/identity"
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/EventBudget.olean" EventBudget.lean
lean -DwarningAsError=true CheckEventBudget.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" EventBudget EventBudget 6
echo "Sealed selections, summaries, police checks and six theorems matched."
