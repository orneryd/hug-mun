"""Build the test driver and isolated plugin copies without editing a user's checkout."""

import os, subprocess, json, hashlib, sys, shutil
from pathlib import Path
from fit import PLUGIN


def execute(*cmd, log=None):
    subprocess.run(
        cmd,
        check=True,
        cwd=PLUGIN,
        stdout=log,
        stderr=subprocess.STDOUT if log else None,
    )


def driver(out, panel):
    demo = PLUGIN / "demo"
    folder = out / ("post" if panel else "pre")
    folder.mkdir(exist_ok=True)
    for file in ("panel.jsonl", "fresh.jsonl"):
        shutil.copy(demo / file, folder)
    source = (demo / "main.go").read_text()
    # The grade stays in the driver. The plugin sees the raw question only.
    source = source.replace(
        "if ok {", 'fmt.Println("case", set.label,total,tc.Op,kind,ok); if ok {'
    )
    if panel:
        # Grade every question even when Qwen misses a smoke-test prompt.
        # Keep the denied action. Time the selectors separately.
        source = (
            source[: source.index("for _, tc := range")]
            + source[source.index("// The panel is decoded") :]
        )
        source = (
            source[: source.index("var samples []int64")]
            + source[source.index("db := d.db") :]
        )
        source = source.replace('"sort"', "")
        source = source.replace(
            "var aliases =", "//go:embed new.jsonl\nvar newSet string\nvar aliases ="
        )
        source = source.replace(
            '{"fresh", fresh, []string{"opal crane"}}',
            '{"fresh", fresh, []string{"opal crane"}},{"new",newSet,[]string{"cobalt winch"}}',
        )
        source = source.replace(
            'node("lane",',
            'node("spare","Alias",props{"term":"cobalt winch"});edge("spare","DENOTES","subject",nil);node("lane",',
        )
        shutil.copy(panel, folder / "new.jsonl")
    (folder / "main.go").write_text(source)
    execute(
        "go",
        "build",
        "-mod=readonly",
        "-tags",
        "noui,nolocalllm",
        "-o",
        str(folder / "driver"),
        str(folder / "main.go"),
    )


def build(out, name):
    folder = out / name
    folder.mkdir(exist_ok=True)
    target = folder / "plugins"
    target.mkdir(exist_ok=True)
    is_qwen = name in ("stock", "adapter")
    raw = (out / (name + ".json")).read_bytes()
    files = []
    for fn in ("plugin.go", "read.go", "model.go", "artifact.go"):
        text = (PLUGIN / fn).read_text()
        if fn == "artifact.go":
            text = "package main\nconst artifact = " + json.dumps(raw.decode()) + "\n"
        if fn == "model.go":
            if is_qwen:
                # The precomputed lookup includes only a selector's decisions and elapsed time.
                # It contains no graph identifiers, expected operations or expected answers.
                text = """package main
import "encoding/json"
type router struct{weights map[string][]any;bits int}
func load(raw string)(*router,error){
 var r router
 err:=json.Unmarshal([]byte(raw),&r.weights)
 return &r,err
}
func(r *router)choose(q string)string{
 vals,ok:=r.weights[q];if !ok{panic("missing model decision: "+q)}
 return vals[0].(string)
}
"""
            else:
                text = text.replace(
                    "if sum != digest2 && sum != digest8 {",
                    'if sum != digest2 && sum != digest8 && sum != "'
                    + hashlib.sha256(raw).hexdigest()
                    + '" {',
                )
        f = folder / fn
        f.write_text(text)
        files.append(str(f))
    execute(
        "go",
        "build",
        "-mod=readonly",
        "-tags",
        "noui,nolocalllm",
        "-buildmode=plugin",
        "-o",
        str(target / "assistant.so"),
        *files,
    )


def run(out, name, post):
    tag = "post" if post else "pre"
    with (out / f"{tag}-{name}.log").open("w") as f:
        execute(
            "/usr/bin/time",
            "-l",
            str(out / tag / "driver"),
            str(out / name / "plugins"),
            log=f,
        )


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    os.environ.update(
        GOWORK="off",
        GOFLAGS="-modfile=" + str(out / "graph/run.mod"),
        NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED="true",
    )
    for stage in sys.argv[2:]:
        if stage == "pre":
            driver(out, None)
        elif stage == "post":
            driver(out, Path(__file__).with_name("new.jsonl"))
        elif stage.startswith("build:"):
            build(out, stage.split(":")[1])
        else:
            tag, name = stage.split(":")
            run(out, name, tag == "post")
