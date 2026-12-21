#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 - "$1" <<'PY'
from trial import Path,sys,mask,panel,json
root=Path(sys.argv[1])
items=panel()
for arm in ('2','8'):
    with (root/f'predictions-{arm}.jsonl').open('w') as f:
        for d in map(json.loads,(root/'raw.jsonl').read_text().splitlines()):
            if d['op']:
                print(json.dumps(dict(Text=mask(items[d['i']]['question']),Choice=d['op'][arm])),file=f)
PY
cd ../../evidence
export GOWORK=off
for arm in 2 8;do
  export ASSISTANT_MODEL="$2/router-$arm.json" ASSISTANT_PREDICTIONS="$1/predictions-$arm.jsonl"
  go test -modfile="$3" -count=1 -mod=readonly -tags noui,nolocalllm -run '^TestParity$' -v ./heimdall-assistant
done
