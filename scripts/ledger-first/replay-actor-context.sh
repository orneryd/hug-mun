#!/bin/bash
# Offline replay. Supply the verified parser cache and the prior study inputs.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_API_KEY OPENAI_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-actor-context"
s=${SCRATCH_ROOT:?private workspace}
base=${1:?report graphs}
axes=${2:?timeline drafts}
packets=${3:?selective reopening}
windows=${4:?fictional windows}
role=${5:?role match cache}
out=${6:?new private directory}
for dir in "$s" "$base" "$axes" "$packets" "$windows" "$role" "$out";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
export PYTHONPATH="$d" LEAN_PATH="$out/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
ext="$out/extra"
mkdir "$out"
mkdir "$ext" "$LEAN_PATH"
python3 "$d/actor_context_run.py" "$notes" "$out"
"${NLP_PYTHON:?pinned parser environment}" "$d/role_match_parse.py" "$out"
python3 "$d/actor_context_run.py" "$s" "$notes" "$base" "$axes" "$packets" "$windows" "$role" "$out"
"$NLP_PYTHON" "$d/actor_context_subject.py" "$axes" "$ext"
python3 "$d/actor_context_extra.py" "$s" "$notes" "$base" "$axes" "$packets" "$windows" "$role" "$out" "$ext"
cd "$out"
python3 -m unittest test_actor_context test_role_match test_selective_open test_timeline_axes test_pair_alignment
(
  cd "$root/evidence/identity"
  lean -DwarningAsError=true -o "$LEAN_PATH/ActorContext.olean" ActorContext.lean
  lean -DwarningAsError=true CheckActorContext.lean > "$LEAN_PATH/check.txt"
  python3 check_proofs.py "$LEAN_PATH/check.txt" ActorContext ActorContext 8
  lean --run ActorContextMain.lean < "$out/checks.jsonl"
)
python3 "$d/actor_context_score.py" "$s" "$notes" "$base" "$packets" "$out"
python3 "$d/actor_context_score.py" "$s" "$notes" "$base" "$packets" "$ext/protected" protected
for file in "$study"/*.csv;do
  f=${file##*/}
  case "$f" in
    controls.csv) continue ;;
    exploratory-seal.csv|shifts.csv) cmp "$file" "$ext/$f" ;;
    protected-seal.csv) cmp "$file" "$ext/protected/$f" ;;
    extra-*) cmp "$file" "$ext/protected/${f#extra-}" ;;
    *) cmp "$file" "$out/$f" ;;
  esac
done
echo "Actor context replay passed"
