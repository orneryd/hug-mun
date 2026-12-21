#!/bin/bash
# OUT must already contain graph/run.mod from the pinned combined build.
set -eu
c=$(cd "$(dirname "$0")" && pwd)
u=$(cd "$1" && pwd)
models=$(cd "$2" && pwd)
cd "$c/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$u/graph/run.mod" TAGS=noui,nolocalllm,hugmunlive
# Only the isolated, never-installed comparison copy omits the reread.
mkdir -p "$u/control-src"
cp artifact.go plugin.go model.go read.go live.go live_tokens.go live_statements.go build.sh "$u/control-src/"
cp "$u/graph/run.mod" "$u/control-src/go.mod"
python3 - "$u/control-src/live.go" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
text=p.read_text()
assert text.count("if tok == valueSlot || tok == endCitation {")==1
p.write_text(text.replace("if tok == valueSlot || tok == endCitation {","if j < 0 {"))
PY
for bits in 8 2; do
 mkdir -p "$u/$bits" "$u/$bits-once"
 bash build.sh "$models/router-$bits.json" "$u/$bits/assistant.so"
 bash "$u/control-src/build.sh" "$models/router-$bits.json" "$u/$bits-once/assistant.so"
done
