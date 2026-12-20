#!/bin/bash
# Offline comparison from sealed report exports, blind vectors and prior selections.
set -euo pipefail
umask 077
unset OPENAI_API_KEY OPENAI_KEY ALLOW_LUNA PYTHONOPTIMIZE
d=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$d/../.." && pwd)
notes="$root/notes/ai-generated"
study="$notes/temporal-guided-events"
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
python3 -m unittest test_prewrite test_guided_events
python3 focus_witness.py run "$notes" "$s/repeated-events-v1/windows" "$out/native" "$out/police"
python3 guided_observations.py "$notes" "$out/police"
python3 focus_witness.py score "$notes" "$out/police"
python3 guided_events.py "$s" "$notes" "$base" "$s/prewrite-v1" "$out"
python3 guided_events_score.py "$s" "$notes" "$base" "$s/selective-open-v1/trial" "$out"
python3 guided_diagnosis.py "$s" "$base" "$s/selective-open-v1/trial" "$out"
python3 guided_replies.py "$s" "$notes" "$base" "$s/prewrite-v1" "$out"
python3 guided_reply_score.py "$s" "$notes" "$base" "$s/selective-open-v1/trial" "$out/replies"
python3 guided_route.py route "$s" "$out"
python3 guided_route.py score "$notes" "$out"
cd "$root/evidence/identity"
for family in SourceInventory Prewrite GuidedObservations; do
    lean -DwarningAsError=true -o "$LEAN_PATH/$family.olean" "$family.lean"
done
lean -DwarningAsError=true CheckGuidedObservations.lean > "$out/theorems.txt"
python3 check_proofs.py "$out/theorems.txt" GuidedObservations GuidedObservations 5
for phase in windows decoded;do
    lean --run PrewriteMain.lean "$phase" < "$out/$phase.jsonl"
done
lean --run PrewriteMain.lean decoded < "$out/replies/decoded.jsonl"
for file in "$study"/replies/*.csv "$study"/*.csv "$study"/police/*.csv;do
    cmp "$file" "$out/${file#"$study/"}"
done
echo "Guided replay passed"
