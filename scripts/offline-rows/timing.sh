#!/bin/bash
# After build.sh, use absolute paths to the same checkout and output.
set -euo pipefail
umask 077
export GOWORK=off GOMAXPROCS=3 PYTHONDONTWRITEBYTECODE=1
root=$(cd "$(dirname "$0")/../.." && pwd)
src="$root/scripts/offline-rows"
db=$1
out=$2
pkg="$db/experiments/evidence/graphrows"
export ROW_TIMING=1 ROW_FIXTURE="$src/events.json" HGRN_IMAGE="$out/model.hm"
cd "$root/evidence"
rows() {
    local name=$1
    shift
    go test -tags noui,nolocalllm -count=1 -v -modfile="$out/run.mod" -mod=readonly -run '^TestWarm$' "$@" "$src"/demo/*.go > "$out/$name.log" 2>&1
}
if [[ ${3:-all} == all ]]; then
    rows timing -o "$out/row.test" -cpuprofile="$out/rows.pprof"
    mkdir -p "$out/decode"
    cp "$pkg/model.go" "$src/timing/decode_test.go" "$out/decode/"
    (cd "$db" && go test -count=1 -v -o "$out/decode.test" -cpuprofile="$out/decoder.pprof" "$out/decode"/{model.go,decode_test.go}) > "$out/speed.log" 2>&1
fi
python3 - "$pkg/ask.go" "$out" <<'PY'
from pathlib import Path
import json, sys
src, out = map(Path, sys.argv[1:])
original = src.read_text()
line = 'pick, _, err := r.Select(ctx, prompt.String()+" Answer:", offsets)'
assert original.count(line) == 1
copy = out / "control.go"
copy.write_text(original.replace(line, "pick := slices.Index(offsets, slices.Max(offsets))"))
(out / "overlay.json").write_text(json.dumps({"Replace": {str(src):str(copy)}}))
PY
rows bypass -overlay="$out/overlay.json" -o "$out/control.test" -cpuprofile="$out/control.pprof"
for name in timing bypass speed; do grep -q '^PASS$' "$out/$name.log"; done
{ echo 'path,cycle,question,rows,microseconds'
  for name in timing bypass; do
    awk -v p="$name" '/^ROW /{print p "," $2 "," $3 "," $4 "," $5}' "$out/$name.log"
  done
} > "$out/timing.csv"
{ echo 'cycle,tokens,microseconds'
  awk '/^DECODE /{print $2 "," $3 "," $4}' "$out/speed.log"
} > "$out/decode.csv"
