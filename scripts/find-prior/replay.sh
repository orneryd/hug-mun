#!/bin/bash
# Use an empty private output directory. The two public PR refs must be available in repo.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/find-prior"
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
export GOWORK=off OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONPATH="$code/../ledger-first"
mkdir "$out/native"
go build -mod=mod -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/probe" "$code/main.go"
go build -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/repair" "$code/repair/main.go"
go build -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/native/probe" ./ledgerprobe
for file in "$code/main.go" "$code/repair/main.go"; do
    go vet -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm "$file"
done
cd "$code"
python3 -m unittest test_find_prior
python3 amend.py "$out/repair" "$out/audit" "$pub/review.csv"
for arm in review yes no broad;do
    cmp "$out/audit/$arm/results.csv" "$pub/$arm.csv"
done
cd "$root/evidence/identity"
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/FindPrior.olean" FindPrior.lean
lean -DwarningAsError=true CheckFindPrior.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" FindPrior FindPrior 6
echo "Amendment replay and proofs checked. Used recorded votes."
if [[ $# == 2 ]]; then exit 0; fi
scratch=$3
cd "$code"
python3 witness.py run "$scratch" "$notes" "$out"
python3 witness.py score "$notes" "$out" "$pub"
for f in vehicles relations;do cmp "$pub/$f.csv" "$out/$f.csv";done
mkdir "$out/dual" "$out/wide"
python3 discover.py "$scratch" "$notes" "$out"
python3 discover.py "$scratch" "$notes" "$out/dual" dual
ln -s ../rank "$out/wide/rank"
cp "$out/seal.csv" "$out/wide/"
for arm in . wide dual;do
    width=wide
    if [[ "$arm" == . ]]; then width=two;fi
    cmp "$pub/$arm/seal.csv" "$out/$arm/seal.csv"
    python3 packet.py "$scratch" "$notes" "$out/$arm" "$width"
    python3 prior_score.py "$scratch" "$notes" "$out/$arm" "$pub/$arm"
    for f in suite coverage; do cmp "$pub/$arm/$f.csv" "$out/$arm/$f.csv";done
    target=$arm
    if [[ "$arm" == wide ]]; then target=.;fi
    for f in pairs summary paths;do cmp "$pub/$target/$f.csv" "$out/$arm/$f.csv";done
done
echo "All sealed results reproduced."
