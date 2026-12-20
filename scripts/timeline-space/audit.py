"""Validate frozen responses and measure what literal expansion would cost."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from packet import bank_for, checks
from reader import load
from repeat import encode

from copy_line import digest, tasks
from legend import cost, display, expand


def model(s, notes, out, small):
    folder = out / "short" if small else out
    assigned = {r["name"]: r for r in tasks(s, notes, out, small)}
    scores = csv_rows(folder / "copy.csv")
    raw = [
        json.loads(x)
        for x in (folder / "reader-private.jsonl").read_text().splitlines()
    ]
    modes = (
        ("plain", "legend", "three", "three_legend") if small else ("plain", "legend")
    )
    expected = {(name, m) for name in assigned for m in modes}
    summary = defaultdict(Counter)
    for r, (name, mode, response) in zip(scores, raw, strict=True):
        assert r["question"] == name and r["method"] == mode
        expected.remove((name, mode))
        case = assigned[name]
        assert (
            digest(case[mode]) == r["input_sha"] and digest(response) == r["output_sha"]
        )
        hit = int(case["target"].split() == response.split())
        inside = int(" ".join(case["target"].split()) in " ".join(response.split()))
        assert int(r["exact"]) == hit and (not small or int(r["contains"]) == inside)
        assert (
            len(case[mode]) == int(r["chars"]) <= 32000
            and int(r["prompt_tokens"]) < 16284
        )
        group = "fiction" if name == "fixture" else ("short" if small else "full")
        summary[group, mode].update(
            n=1, exact=hit, contains=inside, length=int(r["finish"] == "length")
        )
    assert not expected
    return [dict(group=g, arm=m, **v) for (g, m), v in sorted(summary.items())]


def audit(s, notes, out):
    verify(notes, out, "seal.csv", "timeline-space")
    graphs, _ = checks(notes)
    paths = {r["name"]: r for r in csv_rows(out / "paths.csv")}
    valid = {
        (r["name"], r["method"]): r
        for r in csv_rows(out / "evidence.csv")
        if r["status"] == "valid"
    }
    counts = defaultdict(Counter)
    for file in sorted((out / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", file.stem, graphs[file.stem])
        for name, options in load(file).items():
            p = options["Pair"]
            if p["mode"] != "legend":
                continue
            text = display(bank, p["rows"], p["words"])
            full = expand(text)
            assert full == encode(bank, p["rows"], set())[0]
            assert set(map(tuple, options["prior"]["rows"])) <= set(
                map(tuple, p["rows"])
            )
            maximum = int(paths[name]["ceiling"])
            assert cost(text) <= maximum and len(text) <= 32000
            chars = len(full)
            tokens = cost(full)
            measured = (name, "prior") in valid
            delta = (
                int(valid[name, "Pair"]["present"])
                - int(valid[name, "prior"]["present"])
                if measured
                else 0
            )
            for label in ("all", file.stem.split("-")[0]):
                counts[label].update(
                    changed=1,
                    over_char=int(chars > 32000),
                    over_tokens=int(tokens > maximum),
                    fits=int(tokens <= maximum and chars <= 32000),
                    added_on_mapped=int(paths[name]["Pair_added"]) if measured else 0,
                    cited=delta,
                )
    save(out / "expansion.csv", [dict(split=k, **v) for k, v in sorted(counts.items())])


if __name__ == "__main__":
    args = list(map(Path, sys.argv[1:]))
    if (args[2] / "copy.csv").exists():
        save(args[2] / "readout.csv", model(*args, False) + model(*args, True))
    audit(*args)
