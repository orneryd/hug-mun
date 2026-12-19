#!/bin/bash
# No model calls. Use pinned private inputs and previously downloaded dispatch snapshots.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
s=${SCRATCH_ROOT:-"$w/scratch"}
lab=${1:?Supply a new absolute output directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
p=$(command -v python3)
prior="$s/temporal-assertions-v1"
b="$s/beam-full-2026-12-17"
f="$s/ledger-first-2026-12-17"
hints="$s/temporal-hints-v1"
hn="$w/notes/ai-generated/temporal-hints"
n="$w/notes/ai-generated/temporal-agreement"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
unset ALLOW_LUNA PYTHONOPTIMIZE
mkdir "$lab/output" "$LEAN_PATH"
cp "$n/proposals.csv" "$lab/output/"
sh "$w/evidence/identity/check-optional-hints.sh"
sh "$w/evidence/identity/check-claim-agreement.sh"
cp "$LEAN_PATH/claim-agreement.txt" "$lab/output/"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d"; "$p" -m unittest test_agreement test_hints test_attach)
"$p" "$d/agreement_routes.py" "$n" "$lab/output"
"$p" "$d/agreement_trial.py" "$f" "$prior" "$lab" "$lab/output"
"$p" "$w/scripts/beam-full/test_temporal_overlay.py" "$b" "$lab/corrected"
"$p" "$d/agreement_audit.py" "$b" "$lab/corrected" "$hn" "$hints" "$lab/output"
"$p" "$d/agreement_overlap.py" "$b" "$lab/output"
"$p" "$d/agreement_dispatch.py" "$s/temporal-agreement-v1/corpus" "$lab/output"
"$p" "$d/agreement_cypher.py" "$s/temporal-agreement-v1/corpus" "$lab"
"$p" "$d/agreement_templates.py" "$b/upstream/src" "$lab/output"
for x in "$lab/output"/*
do
  cmp "$x" "$n/$(basename "$x")"
done
echo "Replayed decisions, tables, dispatch snapshot and theorem inventory match."
