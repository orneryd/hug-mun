#!/bin/bash
# Inputs are the same private scratch root, the earlier probe directory
# including run.mod, the sealed claim-paths run and a fresh output path.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOWORK=off GOMAXPROCS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
s=${1:?scratch}
old=${2:?find-prior run}
previous=${3:?claim-paths run}
out=${4:?new output}
[[ "$s" == /* && "$old" == /* && "$previous" == /* && "$out" == /* ]]
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
pub="$notes/statement-rank"
export PYTHONPATH="$code/../claim-paths:$code/../find-prior:$code/../ledger-first"
mkdir "$out"
ln -s "$old/probe" "$out/probe"
ln -s "$old/native" "$out/native"
cd "$root/evidence"
go build -mod=readonly -modfile="$old/run.mod" -tags noui,nolocalllm -o "$out/bundle" "$code/bundle.go"
go test -race -count=1 -mod=readonly -modfile="$old/run.mod" -tags noui,nolocalllm "$code/bundle.go" "$code/bundle_test.go"
go vet -mod=readonly -modfile="$old/run.mod" -tags noui,nolocalllm "$code/bundle.go" "$code/bundle_test.go"
cd identity
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/SupportGroups.olean" SupportGroups.lean
lean -DwarningAsError=true CheckSupportGroups.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" SupportGroups SupportGroups 6
cd "$code"
python3 -m unittest test_statements
python3 witness_statements.py run "$s" "$notes" "$previous" "$out"
python3 witness_statements.py score "$notes" "$out" "$pub"
for study in supports alternatives;do
    python3 "$study.py" run "$s" "$notes" "$out"
    python3 "$study.py" score "$notes" "$out" "$pub"
done
for name in vehicles witness support withdrawals robustness alternatives survivors survival; do
    cmp "$pub/$name.csv" "$out/$name.csv"
done
echo "Vehicle projections, withdrawals and proofs matched."
if [[ ${5:-all} == police ]];then exit 0;fi
python3 collect_statements.py "$s" "$notes" "$old" "$previous" "$out"
cmp "$pub/seal.csv" "$out/seal.csv"
python3 ../find-prior/packet.py "$s" "$notes" "$out"
python3 ../find-prior/prior_score.py "$s" "$notes" "$out" "$pub"
python3 readout.py "$s" "$notes" "$out" "$pub"
for name in paths pairs suite summary changes coverage prior comparisons excerpt-counts excerpt-summary;do
    cmp "$pub/$name.csv" "$out/$name.csv"
done
echo "All study tables matched."
