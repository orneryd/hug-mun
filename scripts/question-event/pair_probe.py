"""After scoring only. Contrast cited replies with the nearest-size uncited eligible reply."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from contribution import request
from local_score import parts
from measure import save
from target import LIGHT, actions, bind


def collect(batch, text, rows, gap, want, eligible, docs, parents, fees, pos):
    others = [k for k in parents if k not in want and eligible[pos[k]]]
    for k in sorted(gap):
        if not others:
            continue
        other = min(others, key=lambda j: (abs(fees[j] - fees[k]), j))
        ids = [parents[k], k, parents[other], other]
        batch.append([text, rows, [docs[j]["content"] for j in ids]])


def measure(query, verbs, text, rows):
    index = defaultdict(list)
    for a in actions(0, text, rows):
        index[a.verb].append(a)
    _, family, state = bind(*query, index, {0})
    words = request(query[0])[0]
    return {
        "verb": int(bool(verbs.intersection(index))),
        "compatible": int(bool(family)),
        "unique": int(state == "bound"),
        "words": len(words & request(text)[0]),
        "piece": max((len(words & request(p)[0]) for p in parts(text)), default=0),
    }


def run(out):
    pairs = json.loads((out / "diagnostic.json").read_text())
    results = defaultdict(Counter)
    for text, rows, items in pairs:
        qverbs = {a.verb for a in actions(None, text, rows) if a.verb not in LIGHT}
        a, b, c, d = [measure((text, rows), qverbs, t, r) for t, r in items]
        for side, v, w in (
            ("parent", a, c),
            ("reply", b, d),
            ("reply_vs_parent", b, a),
        ):
            for name in v:
                results[side, name].update(
                    n=1,
                    first=v[name],
                    second=w[name],
                    wins=int(v[name] > w[name]),
                    ties=int(v[name] == w[name]),
                    losses=int(v[name] < w[name]),
                )
    save(
        out / "probe.csv",
        [dict(side=side, metric=m, **v) for (side, m), v in results.items()],
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
