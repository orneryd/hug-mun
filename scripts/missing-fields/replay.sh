#!/bin/bash
# Requires the private snapshot and matching earlier graph probes.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=${1:?scratch root}
old=${2:?find-prior run}
previous=${3:?claim-paths run}
base=${4:?event-budget run}
prior=${5:?assertion-links run}
out=${6:?fresh output}
for x in "$@"; do [[ "$x" == /* ]]; done
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/missing-fields"
export PYTHONPATH="$code/../assertion-links:$code/../event-budget:$code/../statement-rank:$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
cd "$code"
mkdir "$out" "$out/source" "$out/guard"
ln -s "$old/native" "$out/native"
ln -s "$old/probe" "$out/probe"
ln -s ../probe "$out/source/probe"
ln -s ../police.csv "$out/source/police.csv"
python3 -m unittest test_fields test_links_local
bash ../statement-rank/replay.sh "$s" "$old" "$previous" "$out/control" police
python3 ../event-budget/vehicle_budget.py "$s" "$notes" "$out"
cmp "$notes/event-budget/police.csv" "$out/police.csv"
for mode in . source guard;do
    if [[ "$mode" == guard ]];then
        python3 guard.py "$s" "$notes" "$prior" "$out"
    else
        python3 vehicle_fields.py "$s" "$notes" "$prior" "$out/$mode"
        cmp "$pub/$mode/vehicles.csv" "$out/$mode/vehicles.csv"
        python3 fields.py "$s" "$notes" "$base" "$prior" "$out/$mode"
    fi
    cmp "$pub/$mode/seal.csv" "$out/$mode/seal.csv"
    python3 score_fields.py "$s" "$notes" "$base" "$out/$mode"
    python3 field_trace.py "$s" "$notes" "$prior" "$out/$mode"
    for n in numeric paired ordering-summary suite usage stages loss;do
        cmp "$pub/$mode/$n.csv" "$out/$mode/$n.csv"
    done
done
cmp "$pub/source/filters.csv" "$out/source/filters.csv"
python3 compare.py "$notes" "$out"
for n in expansion fragments-read;do cmp "$pub/$n.csv" "$out/$n.csv";done
cd "$root/evidence/identity"
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/AssertionLinks.olean" AssertionLinks.lean
lean -DwarningAsError=true -o "$out/MissingFields.olean" MissingFields.lean
lean -DwarningAsError=true CheckMissingFields.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" MissingFields MissingFields 8
