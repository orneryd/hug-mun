#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 out=$2
"$s/event-equivalence-v1/parse-env/bin/python" - "$out" <<'PY'
import json,sys
from pathlib import Path
import en_core_web_sm
from dependencies import syntax

data=json.loads(Path("fixtures.json").read_text())
work=[(name,j,text) for name,s,q,_ in data for j,text in enumerate((s,q))]
nlp=en_core_web_sm.load(disable=["ner"])
(Path(sys.argv[1])/"controls.json").write_text(json.dumps(list(syntax(nlp,work))))
PY
