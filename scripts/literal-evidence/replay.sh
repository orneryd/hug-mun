#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch}
prior=${2:?preserve-paths run}
budget=${3:?event-budget run}
prev=${4:?evidence-gaps run}
space=${5:?timeline-space run}
out=${6:?new absolute directory}
reader=${7:?GGUF file or original private run directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../literal-evidence
export PYTHONPATH="$PWD:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/literal-evidence"
python3 -m unittest test_literal
python3 ../evidence-gaps/questions.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/joined/police.csv" "$notes/evidence-gaps/police.csv"
python3 lookup.py "$s" "$notes" "$prior/base" "$prev" "$space" "$out"
cmp "$out/lists-seal.csv" "$pub/lists-seal.csv"
python3 pack_words.py "$s" "$notes" "$space" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
if [[ -d "$reader" ]];then
    for lane in reader witnesses;do
        mkdir "$out/$lane"
        cp "$reader/$lane"/{answers.jsonl,answer-seal.csv} "$out/$lane/"
    done
else
    python3 local_reader.py "$s" "$notes" "$out" "$reader" reports
    python3 local_reader.py "$s" "$notes" "$out" "$reader" beam
fi
python3 answers.py "$s" "$notes" "$prior" "$out"
cmp "$out/predictions-seal.csv" "$pub/predictions-seal.csv"
python3 reader_grade.py "$s" "$notes" "$budget" "$out"
python3 literal_scores.py "$s" "$notes" "$out"
python3 ceiling.py "$s" "$notes" "$out"
for f in limits search shortlist selection elapsed minutes coverage bound suite comparisons ordering-summary allocation;do
    cmp "$out/$f.csv" "$pub/$f.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/LiteralEvidence.olean" LiteralEvidence.lean
lean -DwarningAsError=true CheckLiteralEvidence.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" LiteralEvidence LiteralEvidence 5
