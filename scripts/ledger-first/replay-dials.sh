#!/bin/bash
# Offline after private inputs, dependencies and the matching Go toolchain are present.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-attention-dials"
lab=${1:?New absolute scratch directory}
cache=${2:?Archived field vector cache}
db=${3:?Absolute NornicDB checkout at the release revision or rebased research branch}
case "$lab" in /*) ;; *) exit 2 ;; esac
release=6cacad7d26c8d1a49dd6a00b966c58be6383f14a
git -C "$db" merge-base --is-ancestor "$release" HEAD
git -C "$db" diff --quiet "$release" -- go.mod go.sum pkg internal
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY PAPER_EMBED_URL
export PYTHONPATH="$d" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOWORK=off
mkdir "$lab"
mkdir "$lab/output" "$lab/probe" "$lab/probe/plugins"
base=${4:-"$lab/base"}
if [ "$#" -eq 3 ]; then
    bash "$d/replay-activity-action.sh" "$base" "$cache"
fi
for f in "$notes/temporal-activity-action/results/"*.csv; do
    cmp "$f" "$base/output/${f##*/}"
done
(cd "$lab"; python3 -m unittest -v test_dial_rank)
lean -DwarningAsError=true "$w/evidence/identity/DialGateMain.lean"
python3 "$d/dial_train.py" "$lab/output/weights.json"
python3 "$d/dial_adapt.py" "$s" "$notes" "$cache" "$lab/output"
(
    cd "$w/evidence"
    cp go.mod "$lab/run.mod"
    cp go.sum "$lab/run.sum"
    go mod edit -modfile="$lab/run.mod" -replace=github.com/orneryd/nornicdb="$db"
    go build -modfile="$lab/run.mod" -mod=mod -tags noui,nolocalllm -buildmode=plugin -o "$lab/probe/plugins/hugmun.so" ./dials
    go build -modfile="$lab/run.mod" -mod=readonly -tags noui,nolocalllm -o "$lab/probe/db" ./ledgerprobe
)
(
    cd "$lab/probe"
    python3 -u "$d/dial_trial.py" "$s" "$notes" "$cache" "$base" "$lab"
)
(
    cd "$lab"
    GIT_CEILING_DIRECTORIES="$(dirname "$lab")" git apply --no-index "$d/native-attention.patch"
    cd "$db"
    go build -mod=readonly -tags noui,nolocalllm -o "$lab/native" "$lab/experiments/evidence/attention/main.go"
)
python3 "$d/dial_native.py" "$s" "$notes" "$cache" "$base" "$lab" "$lab/native"
python3 "$d/dial_gate.py" "$s" "$notes" "$base" "$lab"
python3 "$d/dial_score.py" "$s" "$notes" "$base" "$lab"
for f in "$n/results/"*; do
    cmp "$f" "$lab/output/${f##*/}"
done
echo 'Matched both seals, event counts, field and native rankings, gate checks and scores.'
