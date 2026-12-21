#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
prior=${2:?preserve-paths run}
trace=${3:?source-traces run}
dialogue=${4:?dialogue-links run}
out=${5:?new private directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../topic-return
export PYTHONPATH="$PWD:$PWD/../dialogue-links:$PWD/../source-traces:$PWD/../episode-context:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/topic-return"
python3 -m unittest test_return
python3 recurrence.py "$s" "$notes" "$prior" "$dialogue" "$out" > "$out/rank.log" 2>&1
cmp "$out/rank-seal.csv" "$pub/rank-seal.csv"
python3 return_pack.py "$s" "$notes" "$trace" "$dialogue" "$out" >"$out/layout.log" 2>&1
cmp "$out/seal.csv" "$pub/seal.csv"
python3 measure_return.py "$s" "$notes" "$trace" "$dialogue" "$out" >"$out/score.log" 2>&1
python3 vehicle_mentions.py propose "$s" "$notes" "$prior" "$out"
python3 vehicle_mentions.py score "$s" "$notes" "$prior" "$out"
python3 before_rank.py build "$s" "$notes" "$prior" "$out"
python3 before_rank.py grade "$s" "$notes" "$prior" "$out"
python3 ../evidence-gaps/questions.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/joined/police.csv" "$notes/evidence-gaps/police.csv"
cp "$trace"/{filter.csv,masked.json} "$out/"
cmp "$out/filter.csv" "$notes/source-traces/filter.csv"
python3 ../source-traces/redacted.py "$notes" "$prior" "$out"
cmp "$out/incidents.csv" "$notes/dialogue-links/incidents.csv"
python3 one_reply.py "$s" "$notes" "$trace" "$dialogue" "$out"
cmp "$out/compact-seal.csv" "$pub/compact-seal.csv"
python3 measure_small.py "$s" "$notes" "$trace" "$dialogue" "$out"
for name in associations changes compact-seal effects eligibility incidents limits packets pool rank-seal routes seal selected selection-seal sighting-seal sightings small-effects small;do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/TopicReturn.olean" TopicReturn.lean
lean -DwarningAsError=true CheckTopicReturn.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" TopicReturn TopicReturn 6
