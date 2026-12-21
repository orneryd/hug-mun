"""Add timing to the isolated host. Source queries and plugin actions stay unchanged."""

from pathlib import Path
import os, subprocess, sys

root = Path(sys.argv[1]).resolve()
plugin = Path(__file__).resolve().parents[2] / "evidence/heimdall-assistant"
code = (root / "driver.go").read_text()


def change(a, b):
    global code
    assert code.count(a) == 1, a
    code = code.replace(a, b)


change("import (", 'import (\n"runtime/pprof"')
change("reads int", "reads int; nanos [5]int64; counts [5]int")
change(
    "d.reads++",
    """d.reads++
   t0:=time.Now()
   i:=4
   switch{
   case strings.Contains(stmt,"db.retrieve"):i=0
   case strings.Contains(stmt,"SUPPORTED_BY"):i=1
   case strings.Contains(stmt,"START"):i=2
   case strings.Contains(stmt,"Alias"):i=3
   }
   d.counts[i]++
   defer func(){d.nanos[i]+=time.Since(t0).Nanoseconds()}()
""",
)
change(
    'record["reads"] = d.reads',
    'record["reads"] = d.reads;record["db_ns"]=d.nanos;record["db_counts"]=d.counts',
)
change('"jasper ferry", "willow pier"', '"copper lift","birch tram"')
change(
    "func codes(seed, i, v int) (string, string) {",
    "func codes(seed, i, v int) (string, string) { seed+=101",
)
change(
    "file, e := os.Open(os.Args[3])",
    'if os.Args[3]=="probe"{probe();return};file, e := os.Open(os.Args[3])',
)
code += (Path(__file__).with_name("probe.go.txt")).read_text()
target = root / "meter.go"
target.write_text(code)
os.environ.update(GOWORK="off", GOFLAGS="-modfile=" + str(root / "graph/run.mod"))
subprocess.run(["gofmt", "-w", target], check=True)
for command in ("build", "vet"):
    args = ["go", command, "-mod=readonly", "-tags", "noui,nolocalllm,hugmunlive"]
    if command == "build":
        args += ["-o", root / "driver"]
    subprocess.run(args + [target], cwd=plugin, check=True)
