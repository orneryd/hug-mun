"""Regrade every recorded generation independently of the printed score totals."""

import csv, json, sys
from collections import Counter
from pathlib import Path
from generate import grade, legal, pair
from release_check import main as verify_changes

root = Path(sys.argv[1])
for path, expected in [
    (root, dict(plain=8, field=8, row=8, dated=31)),
    (root / "mid", dict(plain=14, flags=16, dated=21, both=16, vote=32)),
]:
    data = json.loads((path / "data.json").read_text())
    cases = data["cases"]
    with (path / "samples.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(cases) == 32
    assert len(rows) == len(cases) * len(expected)
    assert {(int(r["case"]), r["mode"]) for r in rows} == {
        (i, m) for i in range(32) for m in expected
    }
    exact = Counter()
    for r in rows:
        case = cases[int(r["case"])]
        assert r["day"] == case["day"] and int(r["graph"]) == case["seed"]
        history = data["histories"][case["seed"]]
        valid = legal(history, case["day"])
        assert case["answer"]["result"] == ["unknown", "status", "conflict"][len(valid)]
        if len(valid) == 1:
            got = case["answer"]["rows"][0]
            assert got["value"] + "|" + got["source"] == pair(valid[0]) == r["ref"]
        else:
            assert r["ref"] == "HOLD"
        assert 0 < int(r["tokens"]) <= 32
        assert grade(r["output"], history, r["ref"]) == r["grade"]
        exact[r["mode"]] += int(r["grade"] == "correct")
    assert exact == expected
    print(exact)
verify_changes(root / "mid")
