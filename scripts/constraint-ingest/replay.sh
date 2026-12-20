#!/bin/bash
# Use an empty private output directory. The two public PR refs must be available in repo.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/constraint-ingest"
repo=${1:?NornicDB clone}
out=${2:?absolute path for a new run}
[[ "$out" == /* ]]
mkdir "$out"
export GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1
link=945b20ea038443bd62f28c40326e2897bf10c70a
guided=0a3ac8c898bf44101937263479975e502bdafe1d
base=9316f3b31ab06a44600d2f1a4da838d139b8c112
test "$(git -C "$repo" merge-base "$link" "$guided")" = "$base"
# Overlay the two branches without creating commits or altering either checkout.
mkdir "$out/source"
git -C "$repo" archive "$link" | tar -xf - -C "$out/source"
# Extract the exact guided packages. A git apply within a different repository
# can silently skip hunks outside its working-directory prefix.
git -C "$repo" archive "$guided" pkg/cypher pkg/config | tar -xf - -C "$out/source"
for path in pkg/cypher/guided_traversal.go pkg/cypher/call_rag.go pkg/config/feature_flags.go;do
    test "$(git -C "$repo" rev-parse "$guided:$path")" = "$(git hash-object "$out/source/$path")"
done
test "$(git -C "$repo" rev-parse "$link:pkg/edgelink/link.go")" = "$(git hash-object "$out/source/pkg/edgelink/link.go")"
cd "$root/evidence"
cp go.mod "$out/run.mod"
cp go.sum "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$out/source" \
  -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
go build -mod=mod -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/probe" "$code/main.go"
go vet -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm "$code/main.go"
cd "$code"
python3 trial.py "$out/probe" "$out/general" "$pub/disposition.csv"
python3 trial.py "$out/probe" "$out/binary" "$pub/binary.csv" binary
python3 police.py "$out/probe" "$out/witness" "$pub/police.csv" "$notes"
cmp "$out/general/review/results.csv" "$pub/disposition.csv"
cmp "$out/general/forced/results.csv" "$pub/forced.csv"
cmp "$out/binary/review/results.csv" "$pub/binary.csv"
cmp "$out/witness/review/results.csv" "$pub/police.csv"
cd "$root/evidence/identity"
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/ConstraintIngest.olean" ConstraintIngest.lean
lean -DwarningAsError=true CheckConstraintIngest.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" ConstraintIngest ConstraintIngest 5
echo "Archived decisions reproduced. No model inference in replay."
