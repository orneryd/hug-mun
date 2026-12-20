"""Exploratory repair with one constrained letter per eligible line."""

import json
import shutil
import sys
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from reader import digest, load
from reopen_source_reader import size
from timeline_axes import STUDY, prompt
from timeline_axes_graph import project, select


def prepare(base, lab):
    directory = lab / "retry"
    directory.mkdir(exist_ok=True)
    cases = load(lab / "cases.json")
    calls = []
    costs = []
    messages = {
        r["name"]: r["payload"]["messages"][1]["content"]
        for r in load(lab / "requests.json")
    }
    for row in csv_rows(lab / "orders.csv"):
        if row["status"] != "invalid":
            continue
        name = row["name"]
        case = cases[name]
        bank = load(base / "graph" / (name.rsplit("-", 1)[0] + ".json"))[1]
        used = nooption = excess = 0
        for i in case["order"]:
            options = case["options"][i]
            if not options:
                nooption += 1
                continue
            _, p = prompt(case["q"], [case["lines"][i]], [options], bank)
            block = p["messages"][1]["content"].removeprefix(case["q"] + "\n\n")
            assert block in messages[name]
            p["grammar"] = "root ::= [" + "ABC"[: len(options)] + "X]"
            if used + size(p) > 16000:
                excess += 1
                continue
            used += size(p)
            calls.append(
                {
                    "name": name,
                    "mode": str(i),
                    "n": 1,
                    "chars": size(p),
                    "hash": digest(p),
                    "payload": p,
                }
            )
        costs.append(
            {
                "name": name,
                "chars": used,
                "nooption": nooption,
                "excess": excess,
                "lines": len(case["order"]),
            }
        )
    assert len(costs) == 20
    save(lab / "retry-costs.csv", costs)
    (directory / "requests.json").write_text(json.dumps(calls))
    print(len(calls), flush=True)


def apply(notes, base, lab):
    directory = lab / "retry"
    if not (directory / "reader.csv").exists():
        shutil.copyfile(notes / STUDY / "retry-reader.csv", directory / "reader.csv")
    cases = load(lab / "cases.json")
    inputs = load(directory / "requests.json")
    letters = {}
    for x, r in zip(inputs, csv_rows(directory / "reader.csv"), strict=True):
        assert all(str(x[k]) == r[k] for k in ("name", "mode", "hash", "n", "chars"))
        assert len(r["letters"]) == 1 and r["letters"] in "ABCX"
        letters[r["name"], int(r["mode"])] = r["letters"]
    data = csv_rows(lab / "reader.csv")
    for row in data:
        name = row["name"]
        case = cases[name]
        if select(case, row["letters"])[1] != "invalid":
            continue
        row["letters"] = "".join(letters.pop((name, i), "X") for i in case["order"])
        assert select(case, row["letters"])[1] == "ok"
    assert not letters
    project(
        base, directory, answers={r["name"]: r["letters"] for r in data}, source=lab
    )
    for f in ("orders", "reader"):
        shutil.copyfile(directory / (f + ".csv"), lab / ("retry-" + f + ".csv"))
    files = [
        "retry-costs.csv",
        "retry-orders.csv",
        "retry-reader.csv",
        "retry/checks.jsonl",
        "retry/pointers.csv",
    ]
    save(lab / "retry-seal.csv", [{"file": f, "sha256": sha(lab / f)} for f in files])


if __name__ == "__main__":
    {"prepare": prepare, "apply": apply}[sys.argv[1]](*map(Path, sys.argv[2:]))
