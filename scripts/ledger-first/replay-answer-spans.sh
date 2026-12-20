#!/bin/bash
# Offline comparison from sealed report exports, blind vectors and prior selections.
set -euo pipefail
umask 077
unset OPENAI_API_KEY OPENAI_KEY ALLOW_LUNA PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-answer-spans"
s=${SCRATCH_ROOT:?private input directory}
db=${1:?path to NornicDB PR checkout}
out=${2:?fresh private run directory}
for dir in "$s" "$db" "$out"; do case "$dir" in /*) ;; *) exit 2 ;; esac;done
test "$(git -C "$db" rev-parse HEAD)" = 0a3ac8c898bf44101937263479975e502bdafe1d
git -C "$db" diff --quiet HEAD --
base="$s/event-spans-v1"
mkdir "$out"
mkdir "$out/native" "$out/police" "$out/build"
export LEAN_PATH="$out/build" GOMAXPROCS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$root/evidence"
cp go.mod "$out/run.mod"
cp go.sum "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db" \
  -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
go build -mod=mod -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/native/probe" ./ledgerprobe
cd "$d"
cp "$s/intact-v1/switch.csv" "$out/"
python3 focus_witness.py run "$notes" "$s/repeated-events-v1/windows" "$out/native" "$out/police"
python3 focus_witness.py score "$notes" "$out/police"
python3 answer_spans_police.py project "$notes" "$s/repeated-events-v1/windows" "$out"
cmp "$study/police/choices.csv" "$out/police/choices.csv"
python3 answer_spans_police.py score "$notes" "$out/police"
python3 answer_spans.py "$s" "$notes" "$s/guided-events-v1/replies" "$out"
python3 answer_spans_score.py "$s" "$notes" "$base" "$out"
for file in "$study"/replies/*.csv "$study"/police/*.csv;do
    cmp "$file" "$out/${file#"$study/"}"
done
python3 -m unittest test_intact test_answer_spans
cd "$root/evidence/identity"
for family in Intact AnswerSpans; do
    lean -DwarningAsError=true -o "$LEAN_PATH/$family.olean" "$family.lean"
done
lean -DwarningAsError=true CheckAnswerSpans.lean > "$out/theorems.txt"
python3 check_proofs.py "$out/theorems.txt" AnswerSpans AnswerSpans 4
echo "Answer span replay passed"
