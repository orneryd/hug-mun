"""Build the isolated driver using the published demo's router and graph initialization."""

from pathlib import Path
import sys, os, subprocess

root = Path(__file__).resolve().parents[2]
d = root / "evidence/heimdall-assistant"
u = Path(sys.argv[1]).resolve()
src = (d / "demo/main.go").read_text()
src = src[: src.index("func heap()")]
# Own the one synchronous index build in the disposable fixture. Otherwise
# automatic startup can begin a second build during a measured query.
src = src.replace(
    'db, e := nornicdb.Open("", nil)',
    'cfg:=nornicdb.DefaultConfig();cfg.DeferSearchWarmup=true;db,e:=nornicdb.Open("",cfg)',
)
assert "DeferSearchWarmup" in src
for imp in ("reflect", "runtime", "sort"):
    src = src.replace('"' + imp + '"', "")
src = src.replace("import (", 'import (\n"bytes"\n"net/http"\n"maps"\n"regexp"')
src = src.replace("func graph(state string)", "func graph(seed int)")
src = src.replace('"opal crane"', '"indigo lift"')
src = src.replace(
    'value := []string{"inspection", state}[i]', "value,receipt:=codes(seed,i,0)"
)
src = src.replace('"state": value,', '"state": value,"activeSource":receipt,')
start = src.index('node("receipt"')
end = src.index('edge("lane"', start)
src = (
    src[:start]
    + """for v:=0;v<4;v++{
 val,key:=codes(seed,i,v)
 node(key,"Evidence",props{"state":val,"content":"Recorded "+val,"revision":v})
 edge(id,"SUPPORTED_BY",key,nil)
 if v>0{_,old:=codes(seed,i,v-1);edge(key,"SUPERSEDES",old,nil)}
}
"""
    + src[end:]
)
src += (Path(__file__).with_name("driver.go.txt")).read_text()
f = u / "driver.go"
f.write_text(src)
os.environ.update(GOWORK="off", GOFLAGS="-modfile=" + str(u / "graph/run.mod"))
subprocess.run(["gofmt", "-w", str(f)], check=True)
subprocess.run(
    [
        "go",
        "build",
        "-mod=readonly",
        "-tags",
        "noui,nolocalllm,hugmunlive",
        "-o",
        str(u / "driver"),
        str(f),
    ],
    check=True,
    cwd=d,
)
