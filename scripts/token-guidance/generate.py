"""Constrain actual greedy decoding at every token. Never feed the reference answer to inference."""

import json, sys, time, urllib.request, random, csv, statistics, resource
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "assistant-transfer"))
import qwen

modes = ("plain", "field", "row", "dated")


def pair(row):
    return row["state"] + "|" + row["source"]


def legal(rows, day):
    return [r for r in rows if r["lo"] <= day < r["hi"]]


def grammar(mode, rows, day):
    if mode == "plain":
        return None
    if mode == "field":
        values, sources = [
            " | ".join(json.dumps(r[f]) for r in rows) for f in ("state", "source")
        ]
        return 'root ::= "HOLD" | (' + values + ') "|" (' + sources + ")"
    if mode == "dated":
        found = legal(rows, day)
        rows = found if len(found) == 1 else []
    return "root ::= " + " | ".join(map(json.dumps, ["HOLD", *map(pair, rows)]))


def complete(mode, rows, day):
    table = "\n".join(f"{r['lo']} to {r['hi']} : {pair(r)}" for r in rows)
    prompt = (
        """<|im_start|>system
Return only the status code and its matching source as Vddd|Rddd (d is a digit). Each row is active from its first date inclusive to its second date exclusive. If exactly one row is active on the requested date copy that pair. If zero or multiple rows are active return only HOLD.<|im_end|>
<|im_start|>user
"""
        + table
        + "\nRequested date: "
        + day
        + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
    t = time.perf_counter_ns()
    params = {
        "prompt": prompt,
        "temperature": 0,
        "seed": 11,
        "cache_prompt": False,
        "n_predict": 32,
    }
    g = grammar(mode, rows, day)
    if g:
        params["grammar"] = g
    req = urllib.request.Request(
        qwen.HOST + "/completion",
        json.dumps(params).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        result = json.load(resp)
    return result["content"], result["tokens_predicted"], time.perf_counter_ns() - t


def grade(text, rows, ref):
    text = text.strip()
    if text == ref:
        return "correct"
    if text == "HOLD":
        return "unnecessary hold"
    if text in {pair(r) for r in rows}:
        return "unsupported selection" if ref == "HOLD" else "wrong time"
    if text in {a["state"] + "|" + b["source"] for a in rows for b in rows}:
        return "mixed"
    return "other"


def main(gguf, out):
    data = json.loads((out / "data.json").read_text())
    ids = list(range(32))
    random.Random(603).shuffle(ids)
    dest = out / "samples.csv"
    with qwen.server(gguf, out, "stock"), dest.open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["case", "graph", "day", "mode", "ref", "output", "grade", "tokens", "ns"]
        )
        for i in ids:
            case = data["cases"][i]
            seed, day = case["seed"], case["day"]
            rows = data["histories"][seed][:: (-1 if seed % 2 else 1)]
            for j in range(4):
                mode = modes[(i + j) % 4]
                text, n, elapsed = complete(mode, rows, day)
                answer = case["answer"]
                ref = "HOLD"
                if answer["result"] == "status":
                    r = answer["rows"][0]
                    ref = r["value"] + "|" + r["source"]
                found = legal(rows, day)
                assert ref == (pair(found[0]) if len(found) == 1 else "HOLD")
                writer.writerow(
                    [i, seed, day, mode, ref, text, grade(text, rows, ref), n, elapsed]
                )
                f.flush()
    print("peak server bytes", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    records = list(csv.DictReader(dest.open()))
    assert len(records) == 128
    for mode in modes:
        vals = [v for v in records if v["mode"] == mode]
        print(
            mode,
            Counter(v["grade"] for v in vals),
            statistics.median(int(v["ns"]) for v in vals) / 1e6,
        )
        print(
            "exact positive",
            sum(v["ref"] != "HOLD" and v["grade"] == "correct" for v in vals),
        )


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve())
