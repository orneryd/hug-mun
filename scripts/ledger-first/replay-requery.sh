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
n="$notes/temporal-requery"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build" "$lab/protected" "$lab/protected/output"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-qualified.sh" "$prior"
fi
for f in "$notes/temporal-qualified/results/"*.csv; do
    cmp "$f" "$prior/output/${f##*/}"
done
for spec in fact-times qualified requery; do
    sh "$w/evidence/identity/check-$spec.sh"
done
cmp "$LEAN_PATH/requery.txt" "$n/requery.txt"
cmp "$LEAN_PATH/qualified.txt" "$notes/temporal-qualified/qualified-final.txt"
cmp "$LEAN_PATH/fact-times.txt" "$notes/temporal-fact-times/fact-times.txt"
(cd "$lab"; python3 -m unittest -v test_requery)
for batch in results protected; do
    if [ "$batch" = results ]; then target="$lab"; set --
    else target="$lab/protected"; set -- --protect
    fi
    for task in trial score; do
        python3 "$d/requery_${task}.py" "$s" "$notes" "$target" "$prior" "$@"
    done
    for f in "$target/output/"*.csv; do
        ref="$n/$batch/${f##*/}"
        if [ ! -f "$ref" ]; then ref="$n/results/${f##*/}"; fi
        if [ ! -f "$ref" ]; then ref="$prior/output/${f##*/}"; fi
        cmp "$f" "$ref"
    done
    for f in "$n/results/"*.csv; do test -f "$target/output/${f##*/}"; done
done
echo "Matched retrieval, second-pass evidence, both rubrics, protected passages and fictional reports."
