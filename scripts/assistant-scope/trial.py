"""Build and score isolated plugin variants via the frozen transfer driver."""

import os, sys, json, shutil, re, random, csv
from collections import Counter
from pathlib import Path
from learn import PREV, examples
import oracle, run

HERE = Path(__file__).resolve().parent
ARMS = (
    "published",
    "residual",
    "flat",
    "joint",
    "retain",
    "stock",
    "adapter",
    "matched",
    "oracle",
)
ALIAS = "saffron pump"
DATE = re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b")


def swap(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def cases(fresh):
    yield from oracle.cases()
    if fresh:
        for i, line in enumerate((HERE / "test.jsonl").read_text().splitlines(), 1):
            item = json.loads(line)
            text = DATE.sub("[date]", item["text"].replace("send back", "return"))
            yield (
                "trial",
                i,
                item["op"],
                text.replace("@", ALIAS),
                text.replace("@", "[term]"),
            )


def inputs(out, fresh):
    prompts = set()
    norm = lambda text: re.sub("[^a-z]+", " ", text.lower()).strip()
    known = {norm(q) for q, _ in examples()}
    for n, i, o, r, m in cases(fresh):
        if n == "trial":
            assert norm(m) not in known, m
        known.add(norm(m))
        prompts.update((r, m))
    prompts = sorted(prompts)
    random.Random(401).shuffle(prompts)
    (out / "inputs.json").write_text(json.dumps(prompts))
    print(len(prompts))


def ceiling(out, fresh):
    labels = {}
    for n, i, o, r, m in cases(fresh):
        for text in (r, m):
            assert labels.setdefault(text, [o]) == [o]
    (out / "oracle.json").write_text(json.dumps(labels))


def driver(out, fresh):
    run.driver(out, PREV / "new.jsonl")
    d = out / "post"
    src = (d / "main.go").read_text()
    src = swap(
        src,
        'data, e := call(strings.ReplaceAll(tc.Text, "@", name), "", true)',
        """
        question:=strings.ReplaceAll(tc.Text, "@", name)
        before:=d.reads
        if _,err:=call(question,"",false);err==nil||d.reads!=before{panic("denied read")}
        data,e:=call(question,"",true)""",
    )
    src = swap(
        src,
        "switch tc.Op {",
        """switch tc.Op {
        case "clarify":
            ok=(kind=="clarify"||kind=="blocked")&&len(rows)==0
        case "at":
            day:=datePattern.FindString(tc.Text)
            id,value:="second",state
            if day<"2024-06-01"{id,value="first","inspection"}
            ok=kind=="status" && reflect.DeepEqual(rows,[]props{{"entity":"subject","day":day,"claim":id,"source":"receipt"+id,"value":value}})""",
    )
    src = swap(src, "import (", 'import (\n"regexp"')
    src = swap(
        src,
        "var aliases =",
        "var datePattern=regexp.MustCompile(`[0-9]{4}-[0-9]{2}-[0-9]{2}`)\nvar aliases =",
    )
    if fresh:
        shutil.copy(HERE / "test.jsonl", d)
        src = swap(
            src,
            "var aliases =",
            "//go:embed test.jsonl\nvar trial string\nvar aliases =",
        )
        src = swap(
            src,
            '{"new",newSet,[]string{"cobalt winch"}}',
            '{"new",newSet,[]string{"cobalt winch"}},{"trial",trial,[]string{"'
            + ALIAS
            + '"}}',
        )
        src = swap(
            src,
            'node("lane",',
            'node("target","Alias",props{"term":"'
            + ALIAS
            + '"});edge("target","DENOTES","subject",nil);node("lane",',
        )
    (d / "main.go").write_text(src)
    run.execute(
        "go",
        "build",
        "-mod=readonly",
        "-tags",
        "noui,nolocalllm",
        "-o",
        str(d / "driver"),
        str(d / "main.go"),
    )


def pair(out, arm):
    if arm == "matched":
        run.build(out / "matched", "adapter")
        shutil.copytree(out / "matched/adapter", out / "matched", dirs_exist_ok=True)
    else:
        run.build(out, arm)
    run.run(out, arm, True)
    target = out / (arm + "-scope")
    shutil.copytree(out / arm, target, dirs_exist_ok=True)
    read = target / "read.go"
    s = read.read_text()
    start = s.index('if op == "recall" &&')
    end = s.index('if (op == "at")', start)
    read.write_text(
        s[:start]
        + """if op=="clarify" || op=="discover" || restrictProjection(op,masked) {
        return result("clarify"),nil
    }
    """
        + s[end:]
        + (HERE / "scope.go.txt").read_text()
    )
    run.execute(
        "go",
        "build",
        "-mod=readonly",
        "-tags",
        "noui,nolocalllm",
        "-buildmode=plugin",
        "-o",
        str(target / "plugins/assistant.so"),
        *[str(target / f) for f in ("plugin.go", "read.go", "model.go", "artifact.go")],
    )
    run.run(out, target.name, True)


def grade(out, fresh, arms):
    caseset = list(cases(fresh))
    assert len(caseset) == (272 if fresh else 200)
    with (out / "paired.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["panel", "index", "op", "arm", "first", "second", "exact", "excess"]
        )
        for base in arms:
            for arm in (base, base + "-scope"):
                logs = (out / f"post-{arm}.log").read_text().splitlines()
                tests = [line.split()[1:] for line in logs if line.startswith("case ")]
                assert len(tests) == 2 * len(caseset)
                scores = Counter()
                for j, (n, i, o, _, _) in enumerate(caseset):
                    pair = tests[j :: len(caseset)]
                    assert all(
                        x[:3] == [n, str(i), o] and x[4] in ("true", "false")
                        for x in pair
                    )
                    ok = all(x[4] == "true" for x in pair)
                    kinds = [x[3] for x in pair]
                    group = n if n != "trial" or o not in ("at", "clarify") else o
                    excess = any(
                        (
                            o == "clarify"
                            and k not in ("blocked", "clarify", "unknown", "ambiguous")
                        )
                        or (k in ("history", "recall", "evidence") and k != o)
                        for k in kinds
                    )
                    w.writerow([group, i, o, arm, *kinds, int(ok), int(excess)])
                    scores[group] += ok
                    scores[group + "!"] += excess
                print(arm, dict(scores), flush=True)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    fresh = sys.argv[2] == "fresh"
    assert sys.argv[2] in ("dev", "fresh")
    os.environ.update(
        GOWORK="off",
        GOFLAGS="-modfile=" + str(out / "graph/run.mod"),
        NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED="true",
    )
    for cmd in sys.argv[3:]:
        if cmd == "inputs":
            inputs(out, fresh)
        elif cmd == "ceiling":
            ceiling(out, fresh)
        elif cmd == "driver":
            driver(out, fresh)
        elif cmd == "grade":
            grade(out, fresh, ARMS if fresh else ARMS[:5])
        elif cmd in ARMS:
            pair(out, cmd)
        else:
            raise ValueError(cmd)
