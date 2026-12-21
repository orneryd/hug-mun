#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 db=$3 out=$4
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
"$py" - "$s" "$out" <<'PY'
import json,sys
from pathlib import Path
from page import Reader
s,out=map(Path,sys.argv[1:])
dest=out/"seeds"
dest.mkdir()
for f in sorted((out/"queries").glob("*.json")):
    r=Reader(s/"chain-reader-v1/final/chains",f.stem)
    rows=[{"cut":p["cut"], "report":[r.keys[i] for i in r.orders["walk"][p["index"],:p["cut"]]]} for p in json.loads(f.read_text())]
    (dest/f.name).write_text(json.dumps(rows))
PY
mkdir "$out/extension"
cp start_again_test.go follow_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$out/extension/"
cd ../../evidence
export TRIAL_DIR="$out"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/extension/*.go
go test -race -count=1 -v "${flags[@]}" -run '^Test(Second|KnownAt)$' "$out"/extension/*.go
go test -count=1 -timeout 30m -v "${flags[@]}" -run '^TestRestart$' "$out"/extension/*.go
