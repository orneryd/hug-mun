#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
u=$(cd "$1" && pwd)
models=$(cd "$2" && pwd)
cd "$here/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$u/graph/run.mod" TAGS=noui,nolocalllm,hugmunlive
# Disposable paired control. No runtime switch can skip verification.
mkdir -p "$u/single"
cp artifact.go plugin.go model.go read.go live.go live_tokens.go live_statements.go build.sh "$u/single/"
cp "$u/graph/run.mod" "$u/single/go.mod"
python3 - "$u/single/live_statements.go" <<'PY'
import sys
from pathlib import Path
f=Path(sys.argv[1])
s=f.read_text()
for before,after in [('if tok == valueSlot || tok == endCitation {','if j < 0 {'),('current, why, e := p.snapshot(c, name, qs)','current, why, e := base, reason, err')]:
    assert s.count(before)==1
    s=s.replace(before,after)
f.write_text(s)
PY
for b in 8 2; do
  mkdir -p "$u/$b" "$u/$b-once"
  bash build.sh "$models/router-$b.json" "$u/$b/assistant.so"
  bash "$u/single/build.sh" "$models/router-$b.json" "$u/$b-once/assistant.so"
done
