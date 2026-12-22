"""One fixed passage per candidate. No references in the parsing or selection path."""

import json
import sys
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from examples import NOTES
from local_score import parts
from owner_rank import question, side, unit
from read_review import snapshot
from reports import table


def clean(text):
    return " ".join(text.split())


def best(q, text):
    choices = []
    for piece in parts(text):
        u = unit(piece, q.words)
        if u and (n := side(q, [u]).answer):
            choices.append((n, clean(piece)))
    return max(choices, key=lambda p: p[0])[1]


def start(s, x, prior, out):
    inputs = {}

    def add(t):
        assert t
        return inputs.setdefault(t, len(inputs))

    toy = json.loads((Path(__file__).parent / "probes.json").read_text())
    mapping = {
        "probes": [add(t) for t in toy],
        "reports": {
            k: [add(clean(v)) for v in parts(r["text"])]
            for k, r in table(NOTES / "reports.csv").items()
        },
        "queries": {},
    }
    for scope, ts, _ in chats(s, False):
        _, docs, *_ = snapshot(s, scope, ts)
        with np.load(prior / "depth" / (scope + ".npz")) as f:
            ids = f["ids"].tolist()
            assert ids == list(docs)
            rank = f["neutral_pairrank"]
        requests = json.loads((x / "queries" / (scope + ".json")).read_text())["reads"]
        rows = []
        for item, r in zip(requests, rank, strict=True):
            q = question(item["text"])
            chosen = [
                ids[j]
                for j in sorted(np.flatnonzero((r > 0) & (r <= 4)), key=lambda j: r[j])
            ]
            rows.append(
                [
                    add(clean(item["text"])),
                    {k: add(best(q, docs[k]["content"])) for k in chosen},
                ]
            )
        mapping["queries"][scope] = rows
    assert sum(map(len, mapping["queries"].values())) == 2000
    (out / "map.json").write_text(json.dumps(mapping))
    (out / "units.json").write_text(json.dumps(list(inputs)))
    print(len(inputs), "unique parser inputs", flush=True)


if __name__ == "__main__":
    start(*map(Path, sys.argv[1:]))
