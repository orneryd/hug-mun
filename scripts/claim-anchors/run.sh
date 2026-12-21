#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOMAXPROCS=3 GOWORK=off PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 OMP_NUM_THREADS=1
s=${1:?prior scratch}
repo=${2:?integration checkout}
model=${3:?local Qwen3 0.6B}
out=${4:?new run folder}
for p in "$@";do [[ "$p" = /* ]];done
case "$(git -C "$repo" rev-parse HEAD)" in
    20ec61109e62acbb2e14e174da54bc726de4d973|513bdeb674e983a2eb253a0e0d17ea9417673200|b883a448b5d36704bb82cf041e24e381317e94ce) ;;
    *) echo "Unexpected database revision" >&2; exit 1 ;;
esac
git -C "$repo" diff HEAD --quiet
cd "$(dirname "$0")"
code=$PWD
ev=$s/event-equivalence-v1
parser="$ev/parse-env/bin/python"
mkdir "$out"
uv pip install --python "$(command -v python3)" --target "$out/tok" --no-deps tokenizers==0.22.2
( set -e
    python3 mine.py "$s/evidence-hold-v1/input" "$out" > "$out/mine.log"
    "$parser" bind.py parse "$out"
    PYTHONPATH="$out/tok:$ev/lib" python3 ../event-equivalence/entail.py "$ev/model" "$out/text.json" "$out/votes.json"
    "$parser" check_frames.py "$out/control"
    PYTHONPATH="$out/tok:$ev/lib" python3 ../event-equivalence/entail.py "$ev/model" "$out/control/text.json" "$out/control/votes.json"
)
python3 bind.py merge "$s/evidence-hold-v1/input" "$out"
source ../evidence-hold/paths.sh
base=$PWD
cd ../../evidence
cp go.mod "$out/run.mod"
cp go.sum "$out/run.sum"
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$repo" \
   -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
go build -mod=mod -modfile="$out/run.mod" -tags noui,nolocalllm -o "$out/graph" "$base/graph.go"
go test -count=1 -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm "$base"/graph{,_test}.go
cd "$base"
python3 review.py "$out" "$model" > "$out/graph.log"
python3 police.py "$notes" "$out" "$model"
python3 score.py "$s" "$out"
python3 export.py "$out"
python3 "$code/assess.py" --test
python3 "$code/assess.py" "$s" "$out"
cd "$code"
(
    export PYTHONPATH="$code/../ledger-first"
    python3 -m unittest test_possible test_neighborhood
    python3 possible.py "$s" "$out"
    python3 decisions.py "$s" "$out"
)
mkdir "$out/build"
cp "$code/native_test.go" "$base/graph.go" "$out/build/"
cd ../../evidence
TRIAL_DIR="$out" go test -count=1 -v -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm "$out"/build/*.go > "$out/native.log"
cd "$code"
VECLIB_MAXIMUM_THREADS=1 python3 refill.py "$s" "$notes" "$out"
python3 next_read.py "$s" "$out"
python3 order_audit.py "$s" "$out"
bash replies.sh "$s" "$out"
python3 exchange_closure.py "$s" "$out"
python3 -m unittest test_state
VECLIB_MAXIMUM_THREADS=1 python3 state.py "$s" "$notes" "$out"
python3 state_score.py "$s" "$out"
for table in "$notes"/claim-anchors/*.csv;do
    cmp "$out/$(basename "$table")" "$table"
done
