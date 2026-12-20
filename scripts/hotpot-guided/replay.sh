#!/usr/bin/env bash
# Apple Silicon, bash, git, uv, curl, Go. Provide clones containing both commits.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE
if [[ $# != 3 ]];then echo 'Usage: bash replay.sh NORNICDB_CHECKOUT HUG_MUN_CHECKOUT NEW_WORKDIR' >&2;exit 2;fi
code=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$1" && pwd)
hm=$(cd "$2" && pwd)
mkdir "$3";cd "$3"
work=$PWD
export GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4 RAYON_NUM_THREADS=3
test "$(git -C "$src" rev-parse HEAD)" = 0a3ac8c898bf44101937263479975e502bdafe1d
git -C "$src" diff --quiet HEAD --
bash "$code/get.sh"
venv/bin/python "$code/prepare.py"
(cd "$src";go vet -tags noui,nolocalllm "$code/main.go";go build -tags noui,nolocalllm -o "$work/trial" "$code/main.go")
INDEX_ALL=1 ./trial >run-all.log 2>&1
mv ranks.jsonl all.jsonl
INDEX_ALL=0 ./trial >run-one.log 2>&1
for f in ranks all;do venv/bin/python "$code/verify.py" "$f";done
shasum -a 256 -c "$code/../../notes/ai-generated/hotpot-guided/results/sealed.sha256"
for f in ranks all;do venv/bin/python "$code/score.py" "$f" > "$f.txt";done
venv/bin/python "$code/diagnose.py" >diagnostic.txt
venv/bin/python "$code/control/police.py" "$hm" prepare
(cd "$src";go vet -tags noui,nolocalllm "$code/control/"*.go;go build -tags noui,nolocalllm -o "$work/control" "$code/control/"*.go)
./control >control.log 2>&1
venv/bin/python "$code/control/police.py" "$hm" score
for f in ranks.csv all.csv ranks-comparisons.csv all-comparisons.csv diagnostic.csv police.csv;do cmp "$f" "$code/../../notes/ai-generated/hotpot-guided/results/$f";done
echo 'All predictions and scores matched.'
