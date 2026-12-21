#!/bin/bash
# Verify decisions independently of the Go inference code. Use only scratch plugins.
set -eu
s=$(cd "$(dirname "$0")" && pwd)
w=$(cd "$1" && pwd)
cd "$s"
python - "$w" <<'PY'
import json,sys
from pathlib import Path
from learn import train
w=Path(sys.argv[1])
for name in ("published","residual","flat","joint","retain"):
    model=json.loads((w/(name+".json")).read_text())
    with (w/(name+".jsonl")).open("w") as f:
        for text in json.loads((w/"inputs.json").read_text()):
            print(json.dumps(dict(Text=text,Choice=train.classify(model,text))),file=f)
PY
cd "$s/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$w/graph/run.mod"
for name in published residual flat joint retain; do
 d="$w/$name-scope"
 cp model_test.go "$d/"
 export ASSISTANT_MODEL="$w/$name.json" ASSISTANT_PREDICTIONS="$w/$name.jsonl"
 go test -count=1 -tags noui,nolocalllm -mod=readonly -run TestParity -v "$d"/*.go
done
