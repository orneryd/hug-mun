"""Compare possible pairs with a shared witness across both hops."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save
from witness import conflicts, domains, inputs, mask

QUERY = """MATCH (a:Observation)-[x:POSSIBLE]->(b:Observation)-[y:POSSIBLE]->(c:Observation)
WHERE a.rid < c.rid
{}
RETURN DISTINCT a.rid, b.rid, c.rid"""


def classify(names, edges):
    result = {}
    for b in sorted(names):
        neighbors = sorted(a for a in names if edges.get((a, b)))
        for a, c in combinations(neighbors, 2):
            together = bool(edges[a, b] & edges[b, c])
            ends = bool(edges.get((a, c)))
            assert not together or ends
            result[a, b, c] = (
                "shared" if together else ("separate" if ends else "impossible")
            )
    return result


def check(native, folder, stage, names, edges):
    expected = classify(names, edges)
    with DB(native / "probe", folder / (stage + ".log")) as db:
        for name in sorted(names):
            db.run("CREATE (:Observation {rid:$id})", {"id": name})
        for (a, b), witnesses in sorted(edges.items()):
            for w in sorted(witnesses):
                db.run(
                    """MATCH (a:Observation {rid:$src}), (b:Observation {rid:$dst})
                    CREATE (a)-[:POSSIBLE {history:$h}]->(b)""",
                    {"src": a, "dst": b, "h": w},
                )
        for joint in (False, True):
            match = QUERY.format("AND x.history = y.history" if joint else "")
            rows = db.run(match)
            desired = sorted(
                p for p, k in expected.items() if not joint or k == "shared"
            )
            assert sorted(map(tuple, rows)) == desired, (
                stage,
                joint,
                len(rows),
                len(desired),
                rows[:2],
            )
    return expected


def run(s, notes, out):
    folder = out / "police"
    native = out / "reports/vehiclesRun/vehicles/native"
    verify(notes, folder, "paths.csv", "event-equivalence/police")
    rows = csv_rows(folder / "hypotheses.csv")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, native, out)
    names = {r["id"] for r in items.values()}
    # Controlled case where every pair can agree in a different history.
    synthetic = {}
    for i, (a, b) in enumerate(combinations("abc", 2)):
        synthetic[a, b] = synthetic[b, a] = {i}
    control = check(native, folder, "triangle", set("abc"), synthetic)
    assert list(control.values()) == ["separate"] * 3
    detail = []
    for stage in ("final", "later29", "later30", "later31"):
        links = [
            r
            for r in rows
            if r["stage"] == stage and r["method"] == "Pair" and int(r["visible"])
        ]
        assert len(links) == len(names) * (len(names) - 1) // 2
        cut = int(links[0]["cut"])
        histories = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
        patterns = sorted(
            {
                tuple(
                    (items[i]["id"], items[j]["id"])
                    for i, j in combinations(items, 2)
                    if h[i][:2] == h[j][:2] and items[i]["place"] == items[j]["place"]
                )
                for h in histories
            }
        )
        edges = {}
        for w, pattern in enumerate(patterns):
            for a, b in pattern:
                for pair in ((a, b), (b, a)):
                    edges.setdefault(pair, set()).add(w)
        assert {(r["a"], r["b"]) for r in links if int(r["feasible"])} == {
            (a, b) for a, b in edges if a < b
        }
        answers = check(native, folder, stage, names, edges)
        for (a, b, c), kind in answers.items():
            detail.append(
                {
                    "stage": stage,
                    "histories": len(histories),
                    "patterns": len(patterns),
                    "a": a,
                    "via": b,
                    "c": c,
                    "result": kind,
                }
            )
    save(out / "chains.csv", detail)


def audit(notes, out):
    truth = {
        r["id"]: (r["entity"], r["place"], r["truth_minute"])
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    data = csv_rows(out / "chains.csv")
    summary = []
    for stage in dict.fromkeys(r["stage"] for r in data):
        part = [r for r in data if r["stage"] == stage]
        for kind in ("shared", "impossible", "separate"):
            paths = [r for r in part if r["result"] == kind]
            correct = sum(
                truth[r["a"]] == truth[r["via"]] == truth[r["c"]] for r in paths
            )
            summary.append(
                {
                    "stage": stage,
                    "result": kind,
                    "paths": len(paths),
                    "end_pairs": len({(r["a"], r["c"]) for r in paths}),
                    "true_paths": correct,
                }
            )
    save(out / "chain-counts.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
    audit(Path(sys.argv[2]), Path(sys.argv[3]))
