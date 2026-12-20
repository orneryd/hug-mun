"""Generate source windows using question text only. No category or reference inputs."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from field_retain import mentions
from measure import save, sha
from operation_router import route, spread
from reader import load
from recursive_reports import READERS, STUDY
from span_read import LIMIT

NAME = "temporal-operation-router"


def restore(bank, parts):
    cost = 0
    selected = {}
    for k, spans in parts.items():
        lines = []
        for idx, a, b in spans:
            start, end, body, kind, risk, dates = bank[k][idx]
            assert 0 <= a < b <= end - start == len(body)
            text = body[a:b]
            lo, hi = start + a, start + b
            cost += len(f"[{k}@{lo}:{hi}] {text}\n")
            if a or b < len(body):
                # Never parse the edge of a partial date as a new fact.
                dates = [
                    [y, m, d] for u, v, m, d, y in mentions(body) if a <= u < v <= b
                ]
                risk = True
            lines.append((lo, hi, text, kind, risk, dates))
        selected[k] = lines
    assert cost <= LIMIT
    return cost, selected


def run(s, notes, prior, lab):
    for r in csv_rows(notes / STUDY / "extended.csv"):
        assert sha(prior / r["file"]) == r["sha256"]
    hashes = {r["scope"]: r["sha"] for r in csv_rows(prior / "graphs.csv")}
    folder = lab / "clips"
    folder.mkdir()
    windows = []
    routes = []
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        assert (
            sha(prior / "graph" / file) == hashes[scope]
            and sha(prior / "pool" / file) == r["pool"]
            and sha(prior / "view" / file) == r["sha"]
        )
        bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        contexts = []
        for i, (record, pools) in enumerate(
            zip(blind, load(prior / "pool" / file), strict=True), 1
        ):
            q = record["question"]
            kind = route(q)
            contexts.append({})
            for arm in READERS:
                size, pointers = spread(bank, pools[arm], q)
                assert size == restore(bank, pointers)[0]
                contexts[-1][arm] = pointers
                routes.append(
                    {
                        "name": f"{scope}-{i}",
                        "arm": arm,
                        "route": kind,
                        "size": size,
                        "turns": len(pointers),
                    }
                )
        path = folder / file
        path.write_text(json.dumps(contexts, separators=(",", ":")))
        windows.append({"file": "clips/" + file, "sha256": sha(path)})
    assert len(routes) == 4000
    save(lab / "routes.csv", routes)
    save(lab / "windows.csv", windows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
