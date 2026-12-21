#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
prior=${2:?preserve-paths run}
trace=${3:?source-traces run}
dialogue=${4:?dialogue-links run}
topic=${5:?topic-return run}
reader=${6:?saved answer-clauses run or local GGUF file}
out=${7:?new private directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../answer-clauses
export PYTHONPATH="$PWD:$PWD/../topic-return:$PWD/../dialogue-links:$PWD/../source-traces:$PWD/../episode-context:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/answer-clauses"
python3 -m unittest test_speech
python3 admission.py "$s" "$notes" "$prior" "$topic" "$out" >"$out/route.log" 2>&1
cmp "$out/route-seal.csv" "$pub/route-seal.csv"
python3 clause_pack.py "$s" "$notes" "$trace" "$dialogue" "$topic" "$out" >"$out/layout.log" 2>&1
cmp "$out/seal.csv" "$pub/seal.csv"
if [[ -d "$reader" ]];then
    cp "$reader"/{generation.jsonl,reader-seal.csv} "$out/"
else
    python3 response_reader.py "$notes" "$out" "$reader"
fi
cmp "$out/reader-seal.csv" "$pub/reader-seal.csv"
python3 reply_grade.py "$s" "$notes" "$trace" "$dialogue" "$out" >"$out/grade.log" 2>&1 || { tail -12 "$out/grade.log";exit 1; }
python3 clarifications.py "$s" "$notes" "$prior" "$out"
python3 test_speech.py "$s" "$notes" "$out"
python3 ../topic-return/vehicle_mentions.py propose "$s" "$notes" "$prior" "$out"
python3 ../topic-return/vehicle_mentions.py score "$s" "$notes" "$prior" "$out"
python3 ../topic-return/before_rank.py build "$s" "$notes" "$prior" "$out"
python3 ../topic-return/before_rank.py grade "$s" "$notes" "$prior" "$out"
for name in eligibility selected associations sightings;do cmp "$out/$name.csv" "$notes/topic-return/$name.csv";done
python3 ../evidence-gaps/questions.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/joined/police.csv" "$notes/evidence-gaps/police.csv"
cp "$trace"/{filter.csv,masked.json} "$out/"
cmp "$out/filter.csv" "$notes/source-traces/filter.csv"
python3 ../source-traces/redacted.py "$notes" "$prior" "$out"
cmp "$out/incidents.csv" "$notes/dialogue-links/incidents.csv"
for name in routes counts controls reader reader-differences packets categories effects simulated incidents;do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/AnswerClauses.olean" AnswerClauses.lean
lean -DwarningAsError=true CheckAnswerClauses.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" AnswerClauses AnswerClauses 6
echo "All tables, seals and proofs checked"
