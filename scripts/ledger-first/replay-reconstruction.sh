#!/bin/bash
# Offline reproduction. Source packets stay private. No API access required.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/build" "$lab/output" "$lab/alt" "$lab/alt/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-reconstruction"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
sh "$w/evidence/identity/check-endpoints.sh"
cmp "$LEAN_PATH/endpoints-axioms.txt" "$notes/temporal-independent/endpoints-axioms.txt"
sh "$w/evidence/identity/check-reconstruct.sh"
cmp "$LEAN_PATH/reconstruct.txt" "$n/reconstruct.txt"
(cd "$d"; python3 -m unittest -v test_reconstruct)
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=2 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
python3 "$w/scripts/beam-full/test_temporal_overlay.py" "$s/beam-full-2026-12-17" "$lab/corrected"
ln -s ../ledgerprobe "$lab/alt/ledgerprobe"
ln -s ../corrected "$lab/alt/corrected"
python3 "$d/reconstruct_trial.py" "$s" "$notes" "$lab"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
python3 "$d/reconstruct_score.py" "$s" "$notes" "$lab"
diff -r "$n/results" "$lab/output"
python3 "$d/reconstruct_trial.py" "$s" "$notes" "$lab/alt" --isolated
cmp "$n/isolated/frozen.csv" "$lab/alt/output/frozen.csv"
python3 "$d/reconstruct_score.py" "$s" "$notes" "$lab/alt"
python3 "$d/reconstruct_compare.py" "$s" "$notes" "$lab"
cp "$lab/alt/output/frozen.csv" "$lab/extension/"
diff -r "$n/isolated" "$lab/extension"
echo "Matched both reconstructions, date evidence, rubric views, controls and fictional reports."
