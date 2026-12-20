#!/bin/bash
# Offline graph and selector replay. No remote model or external judge.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_KEY OPENAI_API_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-role-match"
s=${SCRATCH_ROOT:?private inputs}
base=${1:?completed report graph replay}
axes=${2:?timeline axes draft workspace}
packets=${3:?selective reopening workspace}
windows=${4:?action windows workspace}
out=${5:?new directory}
for dir in "$s" "$base" "$axes" "$packets" "$windows" "$out";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
export PYTHONPATH="$d" LEAN_PATH="$out/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
if [ "${6:-}" != "--verify-existing" ];then
    mkdir "$out"
    python3 "$d/role_match_inputs.py" "$s" "$notes" "$base" "$axes" "$packets" "$out"
    "${NLP_PYTHON:?pinned spaCy environment}" "$d/role_match_parse.py" "$out"
    python3 "$d/role_match_graph.py" "$s" "$notes" "$base" "$axes" "$packets" "$windows" "$out"
    python3 "$d/role_match_boost.py" "$s" "$notes" "$base" "$axes" "$packets" "$windows" "$out"
fi
mkdir -p "$out/build"
cd "$out"
python3 -m unittest test_role_match test_selective_open test_timeline_axes test_pair_alignment
(
    cd "$root/evidence/identity"
    lean -DwarningAsError=true -o "$LEAN_PATH/RoleMatch.olean" RoleMatch.lean
    lean -DwarningAsError=true CheckRoleMatch.lean > "$LEAN_PATH/check.txt"
    python3 check_proofs.py "$LEAN_PATH/check.txt" RoleMatch RoleMatch 9
)
python3 "$d/role_match_score.py" "$s" "$notes" "$base" "$packets" "$out"
python3 "$d/role_match_audit.py" "$s" "$notes" "$base" "$axes" "$packets" "$windows" "$out"
{ cat checks.json; echo; cat pair-checks.json; echo; cat minimum.jsonl; } | lean --run "$root/evidence/identity/RoleMatchMain.lean"
for f in "$study"/*.csv;do
    case "${f##*/}" in contrasts.csv|contrast-key.csv) continue ;; esac
    cmp "$f" "$out/${f##*/}"
done
echo "Role replay passed"
