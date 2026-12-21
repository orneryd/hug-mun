"""Explore a fixed mixing grid on development prompts alone."""

import sys, json
from pathlib import Path
import numpy as np
from learn import train
from oracle import cases


def mix(old, new, weight):
    result = dict(new, rows={})
    for key, row in new["rows"].items():
        if key not in old["rows"]:
            result["rows"][key] = row
            continue
        prior = old["rows"][key]
        w = (1 - weight) * np.array(prior[1:]) * prior[0] + weight * np.array(
            row[1:]
        ) * row[0]
        s = float(max(abs(w).max() / 127, 1e-8))
        result["rows"][key] = [s, *np.rint(w / s).astype(int).tolist()]
    return result


if __name__ == "__main__":
    out = Path(sys.argv[1])
    read = lambda name: json.loads((out / (name + ".json")).read_text())
    new = read("joint")
    best = None
    for name in ("published", "residual"):
        old = read(name)
        for fraction in (0.2, 0.4, 0.6, 0.8):
            m = mix(old, new, fraction)
            scores = [
                sum(train.classify(m, t) == o for n, _, o, _, t in cases() if n == p)
                for p in ("typed", "fresh", "new")
            ]
            print(name, fraction, scores)
            rank = (scores[0] == 128, scores[1] == 24, sum(scores), scores[2])
            if best is None or rank > best:
                best = rank
                (out / "retain.json").write_text(
                    json.dumps(m, separators=(",", ":")) + "\n"
                )
