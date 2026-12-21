#!/bin/bash
# Build only from a dedicated integrated research checkout with graphrows.patch applied.
set -euo pipefail
umask 077
export GOWORK=off GOMAXPROCS=3 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
root=$(cd "$(dirname "$0")/../.." && pwd)
src="$root/scripts/offline-rows"
db=$1
out=$2
mm=$3
mlx=$4
[[ "$db" == /* && "$out" == /* && "$mm" == /* && "$mlx" == /* ]]
git -C "$db" merge-base --is-ancestor b883a448b5d36704bb82cf041e24e381317e94ce HEAD
git -C "$db" apply --reverse --check "$src/graphrows.patch"
mkdir "$out"
PYTHONPATH="$src/../weight-bridge" "$mlx" "$src/pack.py" "$mm" "$out/model.hm"
(cd "$db"; HGRN_IMAGE="$out/model.hm" go test -count=1 -tags noui,nolocalllm ./experiments/evidence/graphrows)
cd "$root/evidence"
cp go.mod "$out/run.mod"
cat go.sum "$db/go.sum" | LC_ALL=C sort -u > "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5 -replace github.com/orneryd/nornicdb="$db"
flags=(-tags noui,nolocalllm -mod=readonly -modfile="$out/run.mod")
ROW_FIXTURE="$src/events.json" go test -count=1 "${flags[@]}" "$src"/demo/*.go
go build "${flags[@]}" -o "$out/demo" "$src/demo/main.go"
cp "$src/ask" "$src/events.json" "$out/"
chmod +x "$out/ask"
"$out/ask" "Where did Mara repair the blue bike?"
