#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY OPENAI_KEY ALLOW_LUNA PAPER_EMBED_URL
export GOMAXPROCS=3 GOWORK=off PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
src=$1
db=$2
out=$3
qwen=$4
mm=$5
py=$6
mlx=$7
root=$(cd "$(dirname "$0")/../.." && pwd)
notes="$root/notes/ai-generated"
bridge="$root/scripts/weight-bridge"
ledger="$root/scripts/ledger-first"
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
mkdir "$out" "$out/base"
ln -s "$mm" "$out/mm"
ln -s "$src/temporal-requery-v1" "$out/base/prior"
(cd "$out"; GIT_CEILING_DIRECTORIES="$(dirname "$out")" git apply --no-index "$ledger/native-attention.patch")
(cd "$db"; go build -tags noui,nolocalllm -mod=readonly -o "$out/native" "$out/experiments/evidence/attention/main.go")
cd "$bridge"
"$mlx" -m unittest test_bridge
"$mlx" check_model.py "$mm"
PYTHONPATH="$ledger" "$py" panel.py "$src" "$notes" "$out"
"$mlx" decode.py "$qwen" "$out"
"$mlx" recurrent.py "$mm" "$out"
"$mlx" free.py "$qwen" "$out"
PYTHONPATH="$ledger" "$py" score.py "$src" "$notes" "$out"
PYTHONPATH="$ledger" "$py" free_score.py "$src" "$out"
for table in "$notes"/weight-bridge/*.csv;do cmp "$table" "$out/$(basename "$table")";done
