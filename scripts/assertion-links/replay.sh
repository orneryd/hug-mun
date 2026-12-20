#!/bin/bash
# Requires the earlier private BEAM snapshot, integrated graph probes and sealed packets.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
old=${2:?find-prior run}
previous=${3:?claim-paths run}
prior=${4:?event-budget run}
out=${5:?fresh output directory}
for d in "$s" "$old" "$previous" "$prior" "$out";do [[ "$d" == /* ]];done
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/assertion-links"
mkdir "$out"
ln -s "$old/probe" "$out/probe"
ln -s "$old/native" "$out/native"
cd "$code"
export PYTHONPATH="$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
python3 -m unittest test_links_local
python3 propose.py "$s" "$notes" "$out"
for name in ingestion input-seal;do cmp "$pub/$name.csv" "$out/$name.csv";done
bash ../statement-rank/replay.sh "$s" "$old" "$previous" "$out/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$out"
cmp "$notes/event-budget/police.csv" "$out/police.csv"
python3 incident.py "$s" "$notes" "$out"
cmp "$pub/incidents.csv" "$out/incidents.csv"
python3 retrieve.py "$s" "$notes" "$prior" "$out"
python3 depth.py "$s" "$notes" "$out"
for mode in . depth;do
    cmp "$pub/$mode/seal.csv" "$out/$mode/seal.csv"
    python3 score_links.py "$s" "$notes" "$prior" "$out/$mode"
    for name in items summary paired suite;do cmp "$pub/$mode/$name.csv" "$out/$mode/$name.csv";done
done
python3 explain.py "$s" "$notes" "$out"
for name in limits gaps traversal;do cmp "$pub/$name.csv" "$out/$name.csv";done
cd "$root/evidence/identity"
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/AssertionLinks.olean" AssertionLinks.lean
lean -DwarningAsError=true CheckAssertionLinks.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" AssertionLinks AssertionLinks 7
echo "Both depths, fictional reports and seven proofs matched."
