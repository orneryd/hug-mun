"""Read line permutations from isolated NornicDB evidence projections."""

import json
import shutil
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import load
from timeline_axes import STUDY

MODES = ("strong", "early", "day", "qwen")


def day(x):
    if x[3] != "O" or x[4] or len(x[5]) != 1 or not all(x[5][0]):
        return 0
    try:
        return date(*x[5][0]).toordinal()
    except ValueError:
        return 0


def select(case, letters):
    opts = case["options"]
    positions = case["order"]
    assert sorted(positions) == list(range(len(opts)))
    selected = [None] * len(opts)
    if len(letters) != len(opts) or set(letters) - set("ABCX"):
        return selected, "skip"
    for i, c in zip(positions, letters, strict=True):
        if c == "X":
            continue
        j = ord(c) - 65
        if j >= len(opts[i]):
            return [None] * len(opts), "invalid"
        selected[i] = sorted(opts[i])[j]
    return selected, "ok"


def permutation(n, indices):
    out = list(range(n))
    assert len(set(indices)) == len(indices) and all(0 <= i < n for i in indices)
    for i, j in zip(sorted(indices), indices, strict=True):
        out[i] = j
    return out


def graph(db, rows):
    db.run("CREATE CONSTRAINT choice_key FOR (d:DraftLine) REQUIRE d.id IS NODE KEY")
    write_batches(
        db,
        """UNWIND $batch AS x
        CREATE (d:DraftLine {id:x.id, series:x.series, idx:x.idx})
        CREATE (s:Evidence {turn:x.turn, lo:x.lo, hi:x.hi, rank:x.rank, offset:x.offset})
        CREATE (d)-[:SUGGESTS]->(s)""",
        rows,
    )
    got = db.run("""MATCH (d:DraftLine)-[:SUGGESTS]->(s:Evidence)
        RETURN d.series AS series,s.rank AS r,s.offset AS pos,d.idx AS idx,s.turn AS turn,s.lo AS lo,s.hi AS hi
        ORDER BY series,r,pos,idx""")
    assert got == sorted(
        [
            [x[k] for k in ("series", "rank", "offset", "idx", "turn", "lo", "hi")]
            for x in rows
        ]
    )
    out = defaultdict(list)
    for series, _, _, i, *_ in got:
        out[series].append(i)
    return out


def run(notes, base, lab):
    if not (lab / "reader.csv").exists():
        shutil.copyfile(notes / STUDY / "reader.csv", lab / "reader.csv")
    raw = csv_rows(lab / "reader.csv")
    inputs = csv_rows(lab / "inputs.csv")
    assert [{k: r[k] for k in inputs[0]} for r in raw] == inputs
    answers = {r["name"]: r["letters"] for r in raw}
    assert len(answers) == len(raw)
    project(base, lab, answers, lab)


def project(base, lab, answers, source):
    cases = load(source / "cases.json")
    rows = []
    groups = []
    scope = None
    for name, case in cases.items():
        folder = name.rsplit("-", 1)[0]
        if folder != scope:
            scope = folder
            bank = load(base / "graph" / (scope + ".json"))[1]
        model, status = select(case, answers.pop(name, ""))
        for mode in MODES:
            series = len(groups)
            keys = []
            for i, opts in enumerate(case["options"]):
                pick = opts[0] if opts else None
                if mode == "qwen":
                    pick = model[i]
                if mode == "early" and pick:
                    pick = min(r for r in opts if r[2] >= 0.9 * pick[2])
                keys.append(None)
                if not pick:
                    continue
                turn, j, _ = pick
                span = bank[str(turn)][j]
                lo, hi = span[:2]
                rank, pos = (day(span), 0) if mode == "day" else (turn, lo)
                if not rank:
                    continue
                keys[-1] = [rank, pos]
                rows.append(
                    {
                        "id": len(rows),
                        "series": series,
                        "idx": i,
                        "turn": turn,
                        "lo": lo,
                        "hi": hi,
                        "rank": rank,
                        "offset": pos,
                    }
                )
            groups.append((name, mode, status if mode == "qwen" else "rank", keys))
    assert not answers
    with DB(base / "probe", lab / "axes.log") as db:
        orders = graph(db, rows)
    output = []
    with (lab / "checks.jsonl").open("w") as checks:
        for series, (name, mode, status, keys) in enumerate(groups):
            indices = orders[series]
            order = permutation(len(keys), indices)
            check = [[[0, 0] if k is None else k for k in keys], order]
            print(json.dumps(check), file=checks)
            output.append(
                {
                    "name": name,
                    "mode": mode,
                    "status": status,
                    "assigned": len(indices),
                    "order": " ".join(map(str, order)),
                }
            )
    save(lab / "orders.csv", output)
    save(lab / "pointers.csv", rows)


def seal(lab):
    files = [
        "cases.json",
        "inputs.csv",
        "reader.csv",
        "orders.csv",
        "pointers.csv",
        "checks.jsonl",
        "costs.csv",
        "policy.csv",
        "clarify.jsonl",
    ]
    files.extend("packets/" + p.name for p in sorted((lab / "packets").glob("*.json")))
    assert len(files) == 109
    save(lab / "seal.csv", [{"file": f, "sha256": sha(lab / f)} for f in files])


if __name__ == "__main__":
    {"run": run, "seal": seal}[sys.argv[1]](*map(Path, sys.argv[2:]))
