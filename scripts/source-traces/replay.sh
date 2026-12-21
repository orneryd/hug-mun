#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
prior=${2:?preserve-paths run}
space=${3:?timeline-space run}
budget=${4:?event-budget run}
out=${5:?new private directory}
reader=${6:?previous source-traces directory or local model file}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out" "$out/base"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../source-traces
export PYTHONPATH="$PWD:$PWD/../episode-context:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/source-traces"
python3 -m unittest test_traces
ln -s "$prior/base/graph/probe" "$out/base/probe"
python3 ../find-prior/discover.py "$s" "$notes" "$out/base"
cmp "$out/base/seal.csv" "$notes/find-prior/seal.csv"
python3 cases.py "$s" "$notes" "$out"
cmp "$out/inputs-seal.csv" "$pub/inputs-seal.csv"
if [[ -d "$reader" ]]; then
    mkdir "$out/inference"
    cp "$reader/inference/decisions.jsonl" "$out/inference/"
    cp "$reader/reader-seal.csv" "$out/"
else
    python3 local_source.py "$notes" "$prior/base" "$out" "$reader"
fi
cmp "$out/reader-seal.csv" "$pub/reader-seal.csv"
python3 trace_index.py "$s" "$notes" "$prior" "$out"
cmp "$out/index-seal.csv" "$pub/index-seal.csv"
python3 trace_pack.py "$s" "$notes" "$prior" "$space" "$out/base" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 trace_grade.py "$s" "$notes" "$budget" "$out"
python3 source_scores.py "$notes" "$out"
python3 scoped.py "$s" "$notes" "$prior" "$out"
cmp "$out/focus-seal.csv" "$pub/focus-seal.csv"
cmp "$out/focused/index-seal.csv" "$pub/focused/index-seal.csv"
python3 - "$s" "$notes" "$prior" "$space" "$out/base" "$out/focused" "$budget" <<'PY'
from pathlib import Path
import trace_pack, trace_grade, sys
s,n,p,z,b,o,t=map(Path,sys.argv[1:])
trace_pack.run(s,n,p,z,b,o,"source-traces/focused")
trace_grade.run(s,n,t,o,"source-traces/focused")
PY
cmp "$out/focused/seal.csv" "$pub/focused/seal.csv"
python3 field_audit.py "$s" "$notes" "$out"
python3 field_guard.py "$notes" "$prior" "$out"
python3 ../evidence-gaps/questions.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/joined/police.csv" "$notes/evidence-gaps/police.csv"
python3 redacted.py "$notes" "$prior" "$out"
python3 record.py "$notes" "$prior" "$out"
python3 losses.py "$s" "$notes" "$out/focused"
for name in traffic controls origins scoped-controls masked-links checked edits edit-seal filter incidents spans native shortlist allocation ordering-summary bound coverage suite focused/{mapping,losses,allocation,ordering-summary,bound,coverage,suite};do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/SourceTraces.olean" SourceTraces.lean
lean -DwarningAsError=true CheckSourceTraces.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" SourceTraces SourceTraces 5
