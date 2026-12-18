"""Bind local predictions to their exact evidence and choose the blinded review sample."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from reader import MODELS, digest, load
from role_infer import (
    CODES,
    CONTROLS,
    batches,
    classify,
    payload_for,
    prepare,
    synthetic,
)


def key(item):
    return item["scope"], item["id"]


def votes(work, group, width=6):
    alias = load(work / "model.json")
    for n, batch in enumerate(batches(load(work / (group + ".json")), width)):
        reply = load(work / "votes" / f"{group}-{n:03}.json")
        sig = digest([MODELS["reader"], payload_for(alias, batch)])
        assert reply["hash"] == sig and reply["finish"] == "stop"
        for x, label in zip(batch, reply["labels"], strict=True):
            assert label in CODES
            yield key(x), label


def original(work):
    records = {}
    for path in sorted((work / "previous" / "dates").glob("*.json")):
        for r in load(path)["rows"]:
            records[key(r)] = r
    assert len(records) == 1311
    return records


def sample(work):
    items = load(work / "beam.json")
    rows = original(work)
    freq = Counter(r["topic"] for r in rows.values())
    repeat = {k for k, r in rows.items() if freq[r["topic"]] > 1}
    groups = defaultdict(list)
    for k, label in votes(work, "beam"):
        groups[label].append(k)
    selected = {k for group in groups.values() for k in sorted(group, key=digest)[:8]}
    return repeat, selected, items


def singles(work, root):
    from context_read import client

    with client() as cli:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
        (work / "model.json").write_text(
            json.dumps({"model_alias": props["model_alias"]})
        )
    assert prepare(work, root) == load(work / "beam.json") and synthetic() == load(
        work / "control.json"
    )
    repeat, selected, subset = sample(work)
    print("repeat sample total", len(repeat), len(selected), len(subset), flush=True)
    (work / "blind.json").write_text(
        json.dumps(
            {
                digest(key(x)): x["input"]
                for x in sorted(subset, key=lambda a: digest(key(a)))
                if key(x) in selected
            }
        )
    )
    (work / "solo.json").write_text(json.dumps(subset))
    (work / "examples.json").write_text(json.dumps(synthetic()))
    classify(work, ("examples", "solo"), 1)


def audit(work, out):
    repeat, selected, subset = sample(work)
    assert subset == load(work / "solo.json")
    batch = dict(votes(work, "beam"))
    solo = dict(votes(work, "solo", 1))
    assert set(solo) == set(batch)
    codes = {key(x): x for x in load(work / "beam.json")}
    assert batch.keys() == codes.keys() == original(work).keys()
    answer = [
        {
            "digest": digest(k),
            "batch": b,
            "isolated": solo.get(k, ""),
            "repeat": k in repeat,
            "sample": k in selected,
            "input_hash": digest(codes[k]["input"]),
        }
        for k, b in batch.items()
    ]
    save(out / "predictions.csv", answer)
    control = dict(votes(work, "control"))
    examples = dict(votes(work, "examples", 1))
    save(
        out / "synthetic.csv",
        [
            {
                "case": i,
                "expected": r[1],
                "batch": control["control", str(i)],
                "isolated": examples["control", str(i)],
            }
            for i, r in enumerate(CONTROLS)
        ],
    )
    return codes, batch, solo, repeat


if __name__ == "__main__":
    singles(*map(Path, sys.argv[1:]))
