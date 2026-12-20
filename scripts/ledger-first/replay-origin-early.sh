#!/bin/bash
# Run with the private Lean build from replay-origin-intersection.sh.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
lab=${1:?New study directory}
prior=${2:?Replayed precision study}
: "${LEAN_PATH:?Use the primary Lean build}"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
mkdir "$lab" "$lab/output"
for task in trial score; do
    python3 "$d/origin_early.py" "$task" "$s" "$notes" "$lab" "$prior"
done
for f in "$notes/temporal-origin-intersection/early/"*.csv; do
    cmp "$f" "$lab/output/${f##*/}"
done
echo "Matched the exploratory early evidence and identifier checks."
