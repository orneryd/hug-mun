#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
prior=${2:?preserve-paths run}
trace=${3:?source-traces run}
out=${4:?new private directory}
for path in "$@"; do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../preserve-paths"
source environment.sh
cd ../dialogue-links
export PYTHONPATH="$PWD:$PWD/../source-traces:$PWD/../episode-context:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/dialogue-links"
python3 -m unittest test_dialogue
python3 test_dialogue.py "$out"
cmp "$out/controls.csv" "$pub/controls.csv"
python3 ../evidence-gaps/questions.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/joined/police.csv" "$notes/evidence-gaps/police.csv"
cp "$trace"/{filter.csv,masked.json} "$out/"
cmp "$out/filter.csv" "$notes/source-traces/filter.csv"
python3 ../source-traces/redacted.py "$notes" "$prior" "$out"
cmp "$out/incidents.csv" "$notes/source-traces/incidents.csv"
python3 contacts.py "$s" "$notes" "$prior" "$out"
python3 reply_search.py "$s" "$notes" "$prior" "$trace" "$out"
cmp "$out/rank-seal.csv" "$pub/rank-seal.csv"
python3 dialogue_pack.py "$s" "$notes" "$trace" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 dialogue_score.py "$s" "$notes" "$trace" "$out"
python3 contained.py "$s" "$notes" "$trace" "$out"
cmp "$out/contained/seal.csv" "$pub/contained/seal.csv"
python3 - "$s" "$notes" "$trace" "$out/contained" <<'PY'
from pathlib import Path
import sys
from dialogue_score import assess
assess(*map(Path,sys.argv[1:]),"dialogue-links/contained")
PY
python3 funnel.py "$s" "$notes" "$out"
python3 reply_windows.py prepare "$s" "$notes" "$out"
python3 reply_windows.py grade "$s" "$notes" "$out"
for name in direct-terms sources contrasts groups ordering routing budget contained/{sources,contrasts,groups,ordering,routing,budget,widths} incidents contacts stages direct windows;do
    cmp "$out/$name.csv" "$pub/$name.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/DialogueLinks.olean" DialogueLinks.lean
lean -DwarningAsError=true CheckDialogueLinks.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" DialogueLinks DialogueLinks 5
