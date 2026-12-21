"""Reuse the pinned Heimdall demo, changing only fixture construction and readout."""

import sys, os, subprocess, json
from pathlib import Path

P = Path(__file__).resolve().parents[2] / "evidence/heimdall-assistant"
out = Path(sys.argv[1]).resolve()
source = (P / "demo/main.go").read_text()


def swap(a, b):
    global source
    assert source.count(a) == 1, a
    source = source.replace(a, b)


source = source[: source.index("for _, tc := range")]
for imp in ("bufio", "reflect", "sort", "strings", "time"):
    swap('"' + imp + '"', "")
swap("func graph(state string)", "func graph(seed int)")
swap(
    '[]string{"2001-01-01", "2024-06-01"}[i], []string{"2024-06-01", "2099-01-01"}[i]',
    '[]string{"2020-01-01", "2024-06-01"}[i], []string{"2024-06-03", "2099-01-01"}[i]',
)
swap(
    'value := []string{"inspection", state}[i]',
    'value:=fmt.Sprintf("V%03d",(seed*97+i*379+143)%1000); src:=fmt.Sprintf("R%03d",(seed*211+i*647+315)%1000)',
)
source = source.replace('"receipt"+id', "src")
swap(
    'for _, state := range []string{"calibrated", "quarantined"} {',
    "for seed:=0;seed<8;seed++ {",
)
swap("d := graph(state)", "d:=graph(seed)")
source += """
 hst,err:=call(`Show the timeline of "opal crane".`,"",true);check(err)
 if hst["result"]!="history"{panic(hst)}
 rows:=hst["rows"].([]props)
 if len(rows)!=2{panic("incomplete graph")}
 for i,day:=range []string{"2024-05-31","2024-06-03","2019-12-31","2024-06-01"} {
    q:=fmt.Sprintf(`What was the state of "opal crane" on %s?`,day)
    before:=d.reads
    if _,e:=call(q,"",false);e==nil||d.reads!=before{panic("denied")}
    data,e:=call(q,"",true);check(e)
    if data["result"]!=[]string{"status","status","unknown","conflict"}[i]{panic(data)}
    if i<2{
      v:=data["rows"].([]props)[0]
      if v["value"]!=rows[i]["state"]||v["claim"]!=rows[i]["claim"]{panic("disagreement")}
      rows[i]["source"]=v["source"]
    }
    line,e:=json.Marshal(props{"seed":seed,"day":day,"answer":data});check(e)
    fmt.Println("CASE",string(line))
 }
 line,e:=json.Marshal(rows);check(e)
 fmt.Println("HISTORY",string(line))
 d.db.Close()
 }
}
"""
if sys.argv[2:] == ["mid"]:
    swap(
        '"2024-05-31","2024-06-03","2019-12-31","2024-06-01"',
        '"2021-03-12","2026-09-18","2017-08-05","2024-06-02"',
    )
else:
    assert not sys.argv[2:]
for name in ("fresh", "panel"):
    (out / f"{name}.jsonl").write_text((P / f"demo/{name}.jsonl").read_text())
f = out / "main.go"
f.write_text(source)
os.environ.update(
    GOWORK="off",
    GOFLAGS="-modfile=" + str(out / "graph/run.mod"),
    NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED="true",
)
subprocess.run(
    [
        "go",
        "build",
        "-mod=readonly",
        "-tags",
        "noui,nolocalllm",
        "-o",
        str(out / "read"),
        str(f),
    ],
    cwd=P,
    check=True,
)
with (out / "reads.log").open("w") as log:
    subprocess.run(
        [str(out / "read"), str(out / "published/plugins")],
        cwd=P,
        stdout=log,
        stderr=subprocess.STDOUT,
        check=True,
    )
lines = (out / "reads.log").read_text().splitlines()
cases = [json.loads(line[5:]) for line in lines if line.startswith("CASE ")]
histories = [json.loads(line[8:]) for line in lines if line.startswith("HISTORY ")]
assert len(cases) == 32 and len(histories) == 8
(out / "data.json").write_text(
    json.dumps(dict(cases=cases, histories=histories), indent=2) + "\n"
)
