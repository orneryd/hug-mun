#!/bin/bash
# Rebuild date-masked frames and replay the fixed reader choices.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-identity-check"
s=${SCRATCH_ROOT:?absolute private data directory}
prior=${1:?absolute path to completed recursive replay}
lab=${2:?new output directory}
parser=${3:?absolute path to pinned parser interpreter}
for dir in "$s" "$prior" "$lab" "$parser"; do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/IdentitySlots.olean" IdentitySlots.lean
    lean -DwarningAsError=true CheckIdentitySlots.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" IdentitySlots IdentitySlots 8
)
python3 "$d/identity_slots_inputs.py" "$s" "$notes" "$prior" "$lab"
"$parser" "$d/identity_slots_parse.py" "$lab/masked.json" "$lab/doc.jsonl"
python3 -u "$d/identity_slots_index.py" "$notes" "$prior" "$lab"
for part in select dates score; do
    python3 "$d/identity_slots_$part.py" "$s" "$notes" "$prior" "$lab"
done
for part in select dates score; do
    python3 "$d/identity_slots_vote.py" "$part" "$s" "$notes" "$prior" "$lab"
done
cat "$lab/checks.jsonl" "$lab/vote/votes.json" | lean --run "$root/evidence/identity/IdentitySlotsMain.lean"
for f in "$study"/*.csv "$study"/vote/*.csv; do
    cmp "$f" "$lab/${f#"$study"/}"
done
echo "Identity replay passed"
