"""Rebuild the response from database rows and locked retrieval decisions alone."""

import json
import subprocess
import sys
from pathlib import Path

from handoff import load, pack, resolve
from present import response, standalone


def query(out, model, docs, pages):
    with (out / "query.log").open("ab") as log:
        proc = subprocess.run(
            [out / "saga", model, "query"],
            input=pack({"docs": docs, "pages": pages}),
            stdout=subprocess.PIPE,
            stderr=log,
            check=True,
        )
    result = [
        json.loads(v)["reports"]
        for v in proc.stdout.split(b"\n")
        if v.startswith(b'{"reports":')
    ]
    assert len(result) == len(pages)
    return result


def run(s, out, model):
    base = out / "chunks-responses"
    requests = 0
    for item in map(
        json.loads, (s / "field-observations-v1/final/fields.jsonl").open()
    ):
        name = item["scope"]
        index = load(out / "handoff" / (name + ".json"))["records"]
        views = list(map(json.loads, (base / (name + ".jsonl")).open()))
        pages = [[v["id"] for v in q["sources"]] for q in views]
        with (out / "handoff" / (name + ".rows")).open("rb") as f:
            docs = {k: resolve(f, index, k) for k in sorted(set().union(*pages))}
        for k, *fields in item["values"]:
            if k in docs:
                docs[k].setdefault("fields", []).append(fields)
        results = query(out, model, docs, pages)
        seeds = map(json.loads, (out / "chunks" / (name + ".preview")).open())
        for expected, rows, sample in zip(views, results, seeds, strict=True):
            payload = response(
                sample,
                rows.__getitem__,
                {k: v.get("fields", []) for k, v in rows.items()},
            )
            assert json.loads(pack(payload)) == expected
            standalone(payload)
            requests += 1
        print(name, flush=True)
    assert requests == 2000
    views = 0
    for path in sorted(base.glob("fiction-*.json")):
        expected = load(path)
        docs = load(out / "handoff" / path.name)["records"]
        ids = [r["id"] for r in expected["sources"]]
        result = query(out, model, docs, [ids])[0]
        assert [result[k] for k in ids] == expected["sources"]
        views += 1
    assert views == 54
    print(requests, views)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
