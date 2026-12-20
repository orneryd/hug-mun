#!/bin/bash
# Recreate code decisions from archived offsets without any inference.
set -eu
umask 077
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-source-witness"
s=${SCRATCH_ROOT:?absolute private scratch directory}
lab=${1:?new absolute output directory}
for dir in "$lab" "$s"; do
  case "$dir" in /*) ;; *) exit 2 ;; esac
done
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 -m unittest test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
sh "$root/evidence/identity/check-source-witness.sh"
cp "$study/pointers.csv" "$lab/"
python3 "$d/witness_gate.py" "$s" "$notes" "$lab"
cmp "$study/seal.csv" "$lab/seal.csv"
lean --run "$root/evidence/identity/SourceWitnessMain.lean" <"$lab/private.json" >"$lab/lean.json"
python3 "$root/scripts/beam-full/test_temporal_overlay.py" "$s/beam-full-2026-12-17" "$lab/corrected"
python3 "$d/witness_score.py" "$s" "$notes" "$lab" "$lab/corrected" "$study/seal.csv"
for f in answers reports outcomes scores paired controls sizes; do
  cmp "$lab/$f.csv" "$study/$f.csv"
done
python3 "$d/witness_diagnostic.py" "$s" "$notes" "$lab" "$study/examples.csv"
python3 "$d/witness_diagnostic_score.py" "$study" "$lab"
for f in examples copies bound ceiling; do
  cmp "$lab/$f.csv" "$study/$f.csv"
done
