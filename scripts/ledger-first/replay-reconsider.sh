#!/bin/bash
# Private inputs and a new build directory are required. No model calls.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-reconsider"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build" "$lab/guarded" "$lab/guarded/output"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-requery.sh" "$prior"
fi
for f in "$notes/temporal-requery/results/"*.csv; do
    cmp "$f" "$prior/output/${f##*/}"
done
for spec in fact-times qualified reconsider retention; do
    sh "$w/evidence/identity/check-$spec.sh"
done
cmp "$LEAN_PATH/reconsider.txt" "$n/reconsider.txt"
cmp "$LEAN_PATH/retention.txt" "$n/retention.txt"
cmp "$LEAN_PATH/qualified.txt" "$notes/temporal-qualified/qualified-final.txt"
cmp "$LEAN_PATH/fact-times.txt" "$notes/temporal-fact-times/fact-times.txt"
(cd "$lab"; python3 -m unittest -v test_reconsider)
for batch in results guarded; do
    if [ "$batch" = results ]; then target="$lab"; set --
    else target="$lab/guarded"; set -- --guard
    fi
    for task in trial score; do
        python3 "$d/reconsider_${task}.py" "$s" "$notes" "$target" "$prior" "$@"
    done
    for f in "$target/output/"*.csv; do
        ref="$n/$batch/${f##*/}"
        if [ ! -f "$ref" ]; then ref="$n/results/${f##*/}"; fi
        if [ ! -f "$ref" ]; then ref="$prior/output/${f##*/}"; fi
        cmp "$f" "$ref"
    done
    for f in "$n/results/"*.csv; do test -f "$target/output/${f##*/}"; done
done
echo "Matched all provisional and verified selections, both rubrics and fictional reports."
