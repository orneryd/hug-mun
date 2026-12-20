#!/bin/bash
# Offline replay from the sealed source packs. Use a new private directory.
set -euo pipefail
umask 077
unset ALLOW_LUNA OPENAI_KEY OPENAI_API_KEY PYTHONOPTIMIZE
root=$(cd "$(dirname "$0")/../.." && pwd)
d="$root/scripts/ledger-first"
notes="$root/notes/ai-generated"
study="$notes/temporal-repeated-events"
s=${SCRATCH_ROOT:?private inputs}
base=${1:?report graphs}
axes=${2:?timeline axes}
packets=${3:?selective reopening}
windows=${4:?action windows}
actor=${5:?actor-context extra/protected workspace}
out=${6:?new directory}
for dir in "$s" "$base" "$axes" "$packets" "$windows" "$actor" "$out";do
    case "$dir" in /*) ;; *) exit 2 ;; esac
done
export PYTHONPATH="$d" LEAN_PATH="$out/build" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
mkdir "$out"
mkdir "$LEAN_PATH"
cd "$out"
python3 -m unittest test_repeated_events test_actor_context test_role_match test_selective_open test_timeline_axes test_pair_alignment
python3 "$d/repeated_search.py" "$s" "$notes" "$base" "$axes" "$packets" "$actor" "$out"
"${NLP_PYTHON:?pinned parser}" "$d/repeated_parse.py" "$out"
args=("$s" "$notes" "$base" "$axes" "$packets" "$out")
python3 "$d/repeated_run.py" "${args[@]}"
python3 "$d/repeated_run.py" "${args[@]}" "$windows"
python3 "$d/repeated_run.py" "$out"
python3 "$d/repeated_pack.py" "${args[@]}"
mkdir "$out/alternative"
python3 "$d/repeated_pack.py" --alternative "$s" "$notes" "$base" "$axes" "$packets" "$out/alternative"
(
 cd "$root/evidence/identity"
 for f in ActorContext RepeatedActions;do
    lean -DwarningAsError=true -o "$LEAN_PATH/$f.olean" "$f.lean"
 done
 lean -DwarningAsError=true CheckRepeatedActions.lean > "$LEAN_PATH/check.txt"
 python3 check_proofs.py "$LEAN_PATH/check.txt" RepeatedActions RepeatedActions 7
 lean --run RepeatedActionsMain.lean < "$out/checks.jsonl"
)
python3 "$d/repeated_score.py" "${args[@]}" "$actor"
python3 "$d/repeated_layout_score.py" "${args[@]}"
python3 "$d/repeated_content.py" "${args[@]}"
for file in "$study/alternative/"*.csv;do
  cmp "$file" "$out/alternative/${file##*/}"
done
for file in "$study"/*.csv;do
  f=${file##*/}
  if [[ "$f" != controls.csv ]];then cmp "$file" "$out/$f";fi
done
echo "Repeated action replay passed"
