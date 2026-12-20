#!/bin/bash
# Run after replay-report-spans.sh in its completed private workspace.
set -eu
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-event-spans"
s=${SCRATCH_ROOT:?absolute private data directory}
lab=${1:?absolute source replay directory}
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=2
cd "$lab"
cmp "$study/extended.csv" "$lab/extended.csv"
cp "$study/reader.csv" "$lab/"
python3 "$d/report_dates.py" "$s" "$notes" "$lab"
cmp "$study/answer-seal.csv" "$lab/answer-seal.csv"
lean --run "$root/evidence/identity/AssertionChoiceMain.lean" <"$lab/batch.json" >"$lab/lean.json"
python3 "$d/report_answer_score.py" "$s" "$notes" "$lab"
for f in "$study"/answer-*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Answer replay passed"
