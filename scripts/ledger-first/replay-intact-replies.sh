#!/bin/bash
# Run after replay-intact.sh with the same SCRATCH_ROOT and private run directory.
set -euo pipefail
umask 077
unset OPENAI_API_KEY OPENAI_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-intact/replies"
s=${SCRATCH_ROOT:?private root}
out=${1:?intact run directory}
previous="$s/guided-events-v1/replies"
test -x "$out/native/probe"
cd "$d"
python3 intact_audit.py "$s" "$notes" "$previous" "$out"
cmp "$out/mixed.csv" "$study/mixed.csv"
python3 intact_replies.py "$s" "$notes" "$previous" "$out"
python3 intact_reply_score.py "$s" "$notes" "$s/event-spans-v1" "$out"
for file in seal comparison counts terms; do
    cmp "$study/$file.csv" "$out/replies/$file.csv"
done
echo "Reply replay passed"
