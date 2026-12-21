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
reader=${6:?saved source-balance run or local GGUF file}
out=${7:?new private directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../source-balance
export PYTHONPATH="$PWD:$PWD/../answer-clauses:$PWD/../topic-return:$PWD/../dialogue-links:$PWD/../source-traces:$PWD/../episode-context:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/source-balance"
python3 -m unittest test_balance
python3 broad.py "$s" "$notes" "$prior" "$topic" "$out" > "$out/route.log" 2>&1
cmp "$out/routes-seal.csv" "$pub/routes-seal.csv"
python3 exchange_pack.py "$s" "$notes" "$trace" "$dialogue" "$out" >"$out/pack.log" 2>&1
cmp "$out/pack-seal.csv" "$pub/pack-seal.csv"
python3 keep_user.py "$s" "$notes" "$trace" "$dialogue" "$out" >"$out/preserve.log" 2>&1
cmp "$out/preserve-seal.csv" "$pub/preserve-seal.csv"
python3 depth.py freeze "$s" "$notes" "$out" >"$out/depth.log" 2>&1
cmp "$out/depth-seal.csv" "$pub/depth-seal.csv"
python3 depth.py count "$s" "$notes" "$out"
python3 paired_reader.py prepare "$s" "$notes" "$trace" "$dialogue" "$topic" "$out"
cmp "$out/prompt-seal.csv" "$pub/prompt-seal.csv"
if [[ -d "$reader" ]];then
    cp "$reader"/{answers.jsonl,answer-seal.csv} "$out/"
else
    python3 paired_reader.py answer "$notes" "$out" "$reader"
fi
cmp "$out/answer-seal.csv" "$pub/answer-seal.csv"
python3 coverage_stage.py "$s" "$notes" "$trace" "$dialogue" "$topic" "$out" > "$out/score.log" 2>&1
python3 history_control.py "$s" "$notes" "$trace" "$dialogue" "$out" > "$out/history.log" 2>&1
python3 read_scores.py "$s" "$notes" "$trace" "$dialogue" "$topic" "$out"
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
python3 corroboration.py "$s" "$notes" "$prior" "$out"
for name in depth routes slots coverage stages changes incidents history history-changes corroboration reader reader-changes;do cmp "$out/$name.csv" "$pub/$name.csv";done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/SourceBalance.olean" SourceBalance.lean
lean -DwarningAsError=true CheckSourceBalance.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" SourceBalance SourceBalance 6
echo "All results, manifests and proofs checked"
