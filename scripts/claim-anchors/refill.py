"""Choose extra evidence without opening any category or reference column."""

import json
import sys
from itertools import zip_longest
from pathlib import Path

import numpy as np
from span_read import inputs

from neighborhood import windows


def fill(seed, n, *orders):
    chosen = dict.fromkeys(seed)
    for wave in zip_longest(*orders):
        for item in wave:
            if len(chosen) == n:
                return list(chosen)
            if item is not None:
                chosen[item] = None
    assert len(chosen) == n
    return list(chosen)


def refill(s, notes, out):
    rows = {
        r["scope"]: r["answers"]
        for r in map(json.loads, (out / "extra.jsonl").read_text().splitlines())
    }
    assert len(rows) == 100
    guided = {
        r["scope"]: r["answers"]
        for r in map(json.loads, (out / "results.jsonl").read_text().splitlines())
    }
    with (out / "refill.jsonl").open("x") as dst:
        for scope, docs, _, sim in inputs(s, notes):
            keys = list(docs)
            assert keys == [
                r["id"]
                for r in json.loads((out / "input" / (scope + ".json")).read_text())[
                    "reports"
                ]
            ]
            positions = {k: i for i, k in enumerate(keys)}
            answers = rows.pop(scope)
            for r, vec, prior in zip(answers, sim, guided.pop(scope), strict=True):
                seed = r["Wide"]
                lexical = r["Deep"][len(seed) :]
                n = len(r["Deep"])
                dense = [keys[i] for i in np.argsort(-vec, kind="stable")[:n]]
                near = [
                    keys[positions[k] + step]
                    for k in seed[:24]
                    for step in (-1, 1)
                    if 0 <= positions[k] + step < len(keys)
                ]
                r["Dense"] = fill(seed, n, dense)
                r["Alternate"] = fill(seed, n, lexical, dense)
                r["Adjacent"] = fill(seed, n, lexical, dense, near)
                reached = set(prior["guided"][len(prior["base"]) : prior["before"]])
                assert reached <= set(seed)
                scores = windows(keys, vec, reached)
                larger = min(2 * n, len(keys))
                for name, values in scores.items():
                    extra = [
                        keys[i] for i in np.argsort(-values, kind="stable")[:larger]
                    ]
                    if name == "Single":
                        assert r["Dense"] == fill(seed, n, extra)
                    else:
                        r[name] = fill(seed, n, extra)
                    r[name + "2"] = fill(r["Dense"], larger, extra)
            print(json.dumps({"scope": scope, "answers": answers}), file=dst)
    assert not rows and not guided


if __name__ == "__main__":
    refill(*map(Path, sys.argv[1:]))
