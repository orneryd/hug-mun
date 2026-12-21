#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 db=$2 out=$3
[[ $(git -C "$db" rev-parse HEAD) == b883a448b5d36704bb82cf041e24e381317e94ce ]]
git -C "$db" diff HEAD --quiet
prior=$s/clause-paths-v1/graph
mkdir "$out/build"
cp register_test.go ../claim-anchors/native_test.go ../evidence-hold/graph.go "$out/build/"
ln -s "$prior/input" "$prior/snapshots.json" "$out/"
cp "$prior/run.mod" "$prior/run.sum" "$out/"
python3 - "$out" <<'PY'
import csv,json,sys
from pathlib import Path
with open("../../notes/ai-generated/temporal-agreement/reports.csv") as f:
    rows=[dict(id=r["id"],text=r["text"]) for r in csv.DictReader(f)]
(Path(sys.argv[1])/"fiction-input.json").write_text(json.dumps(dict(scope="fiction",reports=rows)))
PY
cd ../../evidence
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
export TRIAL_DIR="$out"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out"/build/*.go
go test -race -count=1 -v "${flags[@]}" -run '^Test(Names|KnownAt)$' "$out"/build/*.go
go test -count=1 -timeout 25m -v "${flags[@]}" -run '^TestRegister$' "$out"/build/*.go
