"""Use a caller-scoped private graph. Keep sources distinct from verified events."""

import csv
import json
import sys
from pathlib import Path

from exercise import TODAY, snapshot


def choices(db, term, day, *, allowed):
    from access_host import temporal

    answer = {"result": "blocked", "decision": None, "candidates": []}
    if not allowed:
        return answer
    entities = sorted(db("resolve", term=term))
    answer["result"] = "ambiguous" if len(entities) > 1 else "unknown"
    for key, title in entities:
        status = temporal(db, key, day, "now")
        if len(entities) == 1:
            answer["result"] = status["result"]
        ids = status.get("claims", [status["claim"]] if "claim" in status else [])
        claims = []
        if ids:
            live = {
                c: (lo, hi, val)
                for c, lo, hi, val in db("timeline", key=key)
                if lo <= day < hi
            }
            assert sorted(live) == sorted(ids)
            for c in sorted(ids):
                lo, hi, val = live[c]
                claims.append(
                    {
                        "id": c,
                        "start": lo,
                        "stop": hi,
                        "value": val,
                        "sources": sorted(db("evidence", claim=c)),
                    }
                )
        answer["candidates"].append(
            {"key": key, "title": title, "result": status["result"], "claims": claims}
        )
    return answer


def project(records):
    nodes = []
    edges = []
    for key, content in records.items():
        nodes.append(
            {
                "ID": key,
                "Label": "Entity",
                "Props": {
                    "kind": "report",
                    "key": key,
                    "title": key,
                    "content": content,
                },
            }
        )
        nodes.append({"ID": "alias" + key, "Label": "Alias", "Props": {"term": key}})
        edges.append({"From": "alias" + key, "To": key, "Kind": "DENOTES", "Props": {}})
    return {"Nodes": nodes, "Edges": edges}


def readback(records, ids):
    from access_host import execute, fixture

    with fixture(project(records)) as db:
        for key in ids:
            row = execute(db, "recall", f'Read "{key}".', TODAY)
            assert row["result"] == "recall", row["result"]
            props = row["properties"]
            assert (
                props["key"] == key
                and props["kind"] == "report"
                and props["content"] == records[key]
            )
    return len(ids)


def run(out):
    sys.path.insert(0, str(Path.cwd()))
    from access_host import fixture

    results = {}
    for cutoff in ["2033-06-09", TODAY]:
        with fixture(snapshot(cutoff)) as db:

            def forbidden(*a, **kw):
                raise AssertionError("denied lookup executed")

            assert choices(forbidden, "kite", TODAY, allowed=False) == {
                "result": "blocked",
                "decision": None,
                "candidates": [],
            }
            sample = {
                t: choices(db, t, TODAY, allowed=True)
                for t in ("kite", "tin finch", "slate finch", "dawn sail")
            }
            assert [v["result"] for v in sample.values()] == [
                "ambiguous",
                "conflict",
                "unverified",
                "unknown",
            ]
            assert all(v["decision"] is None for v in sample.values())
            assert [v["key"] for v in sample["kite"]["candidates"]] == ["e1", "e2"]
            assert [
                v["sources"][0][0]
                for item in sample["kite"]["candidates"]
                for v in item["claims"]
            ] == ["s6" if cutoff == TODAY else "s1", "s2"]
            assert [
                (c["value"], c["sources"][0][0])
                for c in sample["tin finch"]["candidates"][0]["claims"]
            ] == [("ready", "s3"), ("missing", "s4")]
            assert (
                not sample["slate finch"]["candidates"][0]["claims"]
                and not sample["dawn sail"]["candidates"]
            )
            results[cutoff] = sample
    (out / "examples-handoff.json").write_text(
        json.dumps(results, sort_keys=True, indent=2) + "\n"
    )
    reports = (
        Path(__file__).resolve().parents[2]
        / "notes/ai-generated/temporal-agreement/reports.csv"
    )
    with reports.open() as file:
        fiction = {v["id"]: v["text"] for v in csv.DictReader(file)}
    total = readback(fiction, list(fiction))
    assert total == 20
    import numpy as np

    count = unique = 0
    files = sorted((out / "orders").glob("*.npz"))
    for file in files:
        data = json.loads((out / "input" / (file.stem + ".json")).read_text())[
            "reports"
        ]
        with np.load(file) as f:
            ids = [data[i]["id"] for i in f["walk"][:, 0]]
            selected = set(ids)
            records = {r["id"]: r["text"] for r in data if r["id"] in selected}
        count += readback(records, ids)
        unique += len(records)
    assert len(files) == 100 and count == 2000
    (out / "roundtrip.csv").write_text(
        f"dataset,scopes,unique_addresses,reads,exact\nfiction,1,20,20,{total}\nBEAM,100,{unique},2000,{count}\n"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
