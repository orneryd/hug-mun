"""Assemble one disposable Go host using the existing demo and stock HTTP client."""

import sys, subprocess, os
from pathlib import Path

here = Path(__file__).resolve().parent
u = Path(sys.argv[1]).resolve()
plugin = here.parents[1] / "evidence/heimdall-assistant"
demo = (plugin / "demo/main.go").read_text()
prev = (here.parent / "live-generation/driver.go.txt").read_text()
head = demo[: demo.index('node("alias"')].replace(
    "func graph(state string)", "func graph(seed int)"
)
head = head.replace(
    'db, e := nornicdb.Open("", nil)',
    'cfg:=nornicdb.DefaultConfig();cfg.DeferSearchWarmup=true;db,e:=nornicdb.Open("",cfg)',
)
assert "DeferSearchWarmup" in head
head = (
    head.replace('"reflect"', '"bytes";"net/http";"maps";"regexp"')
    .replace('"runtime"', "")
    .replace('"sort"', "")
)
tail = demo[demo.index("svc, e :=") : demo.index("func heap()")]
client = prev[
    prev.index('b, e := json.Marshal(props{"prompt"') : prev.index(
        "type question struct"
    )
].replace('"n_predict": 64', '"n_predict": 160')
assert '"n_predict": 160' in client
code = (
    (here / "fixture.go.txt")
    .read_text()
    .replace("// INDEX", tail)
    .replace("// STREAM", client)
)
f = u / "driver.go"
f.write_text(head + code)
os.environ.update(GOWORK="off", GOFLAGS="-modfile=" + str(u / "graph/run.mod"))
subprocess.run(["gofmt", "-w", f], check=True)
subprocess.run(
    [
        "go",
        "build",
        "-tags",
        "noui,nolocalllm,hugmunlive",
        "-mod=readonly",
        "-o",
        u / "driver",
        f,
    ],
    cwd=plugin,
    check=True,
)
