"""Post hoc test of a start that is also an immediate handoff."""

import json
import subprocess
import sys
from pathlib import Path

from epoch_trial import LEAN
from measure import save
from reader import load


def normalize(s, e=None):
    if s["role"] != "S" or not all(
        s[k] for k in ("clean", "ended", "same", "immediate")
    ):
        return
    if e and not (
        s["scope"] == e["priorScope"]
        and e["subject"]
        and e["subject"] == e["priorSubject"]
        and 0 < e["priorTurn"] < s["turn"]
        and s["day"] == e["priorEnd"]
        and not e["schedule"]
    ):
        return
    s["role"] = "H"


def evaluate(name, data):
    return json.loads(
        subprocess.run(
            ["lean", "--run", str(LEAN.with_name(name))],
            input=json.dumps(data) + "\n",
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )


def run(lab):
    dest = lab / "overlap"
    dest.mkdir(exist_ok=True)
    req = load(lab / "requests.json")
    edges = load(lab / "bridges.json")
    for s in req["spans"]:
        normalize(s)
    for e in edges:
        normalize(e["span"], e)
    (dest / "requests.json").write_text(json.dumps(req))
    (dest / "bridges.json").write_text(json.dumps(edges))
    (dest / "lean.json").write_text(
        json.dumps(evaluate("EpochMain.lean", [req["spans"], req["pairs"]]))
    )
    (dest / "bridge-lean.json").write_text(
        json.dumps(evaluate("BridgeMain.lean", edges))
    )


def audit(lab):
    dest = lab / "overlap"
    spans = load(dest / "requests.json")["spans"]
    edges = load(dest / "bridges.json")
    single = load(dest / "cypher.json")
    cross = load(dest / "bridge-cypher.json")
    assert single == load(dest / "lean.json") and cross == load(
        dest / "bridge-lean.json"
    )
    assert single[1] == load(lab / "cypher.json")[1]
    rows = []
    for kind, items, old, new in [
        ("single", spans, load(lab / "cypher.json")[0], single[0]),
        ("cross", [e["span"] for e in edges], load(lab / "bridge-cypher.json"), cross),
    ]:
        for r, a, b in zip(items, old, new, strict=True):
            if a == b:
                continue
            if kind == "cross":
                assert a[1] == b[1]
                a, b = a[0], b[0]
            assert a is None and b == r["day"] + r["amount"] * r["factor"]
            rows.append(
                {
                    "kind": kind,
                    "scope": r["scope"],
                    "turn": r["turn"],
                    "days": b - r["day"],
                }
            )
    save(lab / "overlap.csv", rows)
    print(rows)


if __name__ == "__main__":
    {"run": run, "audit": audit}[sys.argv[1]](Path(sys.argv[2]))
