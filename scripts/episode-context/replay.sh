#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GOMAXPROCS=1
s=${1:?scratch root}
prior=${2:?preserve-paths run}
budget=${3:?event-budget run}
prev=${4:?evidence-gaps run}
space=${5:?timeline-space run}
lit=${6:?literal-evidence run}
db=${7:?isolated integrated NornicDB source}
out=${8:?new directory}
for path in "$@";do [[ "$path" == /* ]];done
mkdir "$out"
cd "$(dirname "$0")/../../evidence"
cp go.mod "$out/run.mod"
cp go.sum "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db" \
    -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
go run -mod=mod -modfile="$out/run.mod" -tags noui,nolocalllm ./decayprobe > "$out/score.log"
sed -n '/^bin,context/,$p' "$out/score.log" > "$out/scores.csv"
cd ../scripts/preserve-paths
source environment.sh
cd ../episode-context
export PYTHONPATH="$PWD:$PWD/../literal-evidence:$PWD/../timeline-space:$PWD/../evidence-gaps:$PWD/../which-clock:$PWD/../topic-history:$PYTHONPATH"
pub="$notes/episode-context"
python3 -m unittest test_episode
python3 ../evidence-gaps/questions.py "$s" "$notes" "$prior" "$out/police"
cmp "$out/police/joined/police.csv" "$notes/evidence-gaps/police.csv"
python3 ../timeline-space/route.py "$s" "$notes" "$prior/base" "$prev" "$out"
cmp "$out/offers-seal.csv" "$notes/timeline-space/offers-seal.csv"
python3 episodes.py "$s" "$notes" "$prior/base" "$space" "$out"
cmp "$out/seal.csv" "$pub/seal.csv"
python3 clock_trial.py "$s" "$notes" "$prior" "$lit" "$out"
python3 echoes.py lock "$s" "$notes" "$out"
python3 grade_episodes.py "$s" "$notes" "$budget" "$out"
python3 episode_audit.py "$s" "$notes" "$out"
python3 clock_scores.py "$s" "$notes" "$lit" "$out"
python3 echoes.py grade "$s" "$notes" "$out"
for f in windows window-deltas allocation bound coverage ordering-summary suite routes days updates reports echo;do
    cmp "$out/$f.csv" "$pub/$f.csv"
done
cd ../../evidence/identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/EpisodeContext.olean" EpisodeContext.lean
lean -DwarningAsError=true CheckEpisodeContext.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" EpisodeContext EpisodeContext 5
