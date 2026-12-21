#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 db=$2 out=$3 parsed=$4 frozen=$5
export FIELD_SELECTION=$out-requests
mkdir "$FIELD_SELECTION"
cp selected.cypher "$FIELD_SELECTION/"
python3 - "$frozen" "$FIELD_SELECTION" <<'PY'
import json,sys
from pathlib import Path
with (Path(sys.argv[1])/"answers.jsonl").open() as f:
    for r in map(json.loads,f):
        sets=[[w[0] for w in a["windows"]] for a in r["answers"]]
        (Path(sys.argv[2])/(r["scope"]+".json")).write_text(json.dumps(sets))
PY
bash graph.sh "$s" "$db" "$out" "$parsed"
cmp "$out/fields.jsonl" "$frozen/fields.jsonl"
