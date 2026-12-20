#!/bin/bash
# Rebuild sealed transformations and re-evaluate recorded offline choices.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-line-evidence"
s=${SCRATCH_ROOT:?absolute private input snapshot}
nlp=${NLP_PYTHON:?isolated Python with the pinned spaCy model}
base=${1:?completed report graph}
prior=${2:?completed recursive replay}
windows=${3:?completed action windows replay}
axes=${4:?completed timeline axes replay}
lab=${5:?new directory}
for dir in "$s" "$base" "$prior" "$windows" "$axes" "$lab" "$nlp";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
mkdir "$lab"
mkdir "$lab/build"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 GOMAXPROCS=1
cd "$lab"
python3 -m unittest test_line_evidence test_timeline_axes test_action_windows test_reopen_source test_operation_router test_activity_instance test_elapsed test_date_links test_identity_slots test_claim_scope test_event_year test_recursive_reports test_report_spans test_dual_path test_choice test_witness test_source_reader test_window_budget test_dial_rank test_dial_contrast
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/LineEvidence.olean" LineEvidence.lean
    lean -DwarningAsError=true CheckLineEvidence.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" LineEvidence LineEvidence 8
)
python3 "$d/timeline_axes.py" "$s" "$notes" "$base" "$lab"
python3 "$d/line_evidence.py" materials "$notes" "$base" "$lab"
"$nlp" "$d/line_evidence_parse.py" "$lab"
python3 "$d/line_evidence.py" project "$base" "$lab"
lean --run "$root/evidence/identity/LineEvidenceMain.lean" < "$lab/lines.jsonl"
"$nlp" "$d/line_evidence_subject.py" "$lab"
python3 "$d/line_evidence_reports.py" run "$notes" "$base" "$windows" "$lab"
python3 "$d/line_evidence_reports.py" score "$notes" "$lab"
python3 "$d/line_evidence_audit.py" "$s" "$base" "$axes" "$lab"
python3 "$d/line_evidence_score.py" "$s" "$notes" "$prior" "$windows" "$axes" "$lab"
python3 "$d/line_evidence_pairs.py" "$s" "$notes" "$lab"
for f in "$study"/*.csv; do
    cmp "$f" "$lab/${f##*/}"
done
echo "Line evidence replay passed"
