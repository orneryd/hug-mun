#!/bin/bash
# Disposable single-client harness. Never copy this test plugin into a server.
set -eu
u=$(cd "$1" && pwd)
models=$(cd "$2" && pwd)
cd "$(dirname "$0")/../../evidence/heimdall-assistant"
export GOWORK=off GOFLAGS="-modfile=$u/graph/run.mod" TAGS=noui,nolocalllm,hugmunlive
mkdir -p "$u"/{8,2,src,pipe}
cp artifact.go plugin.go model.go read.go live.go live_tokens.go live_statements.go build.sh "$u/src/"
cp "$u/graph/run.mod" "$u/src/go.mod"
python3 - "$u/src/model.go" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
symbol='func (r *router) choose(text string) string {'
assert s.count(symbol)==1
# Replace the operation selector only. The existing int8 slot decoder is retained.
s=s.replace(symbol,'''
// The host and harness exchange only a masked question and a single operation.
func (r *router) choose(text string) string {
 b,err:=json.Marshal(text)
 if err!=nil{panic(err)}
 fmt.Printf("\\nROUTE %s\\n",b)
 var op string
 if _,e:=fmt.Scanln(&op);e!=nil{panic(e)}
 for _,name:=range r.ops{if op==name{return op}}
 panic("unexpected operation")
}
func (r *router) unused(text string) string {''')
p.write_text(s)
PY
for b in 2 8; do
 bash build.sh "$models/router-$b.json" "$u/$b/assistant.so"
done
gofmt -w "$u/src/model.go"
bash "$u/src/build.sh" "$models/router-8.json" "$u/pipe/assistant.so"
go vet -tags "$TAGS" -mod=readonly "$u"/src/*.go
python3 ../../scripts/statement-generation/driver.py "$u"
go vet -tags "$TAGS" -mod=readonly "$u/driver.go"
