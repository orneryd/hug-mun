"""Second-pass retrieval. Treat all draft words as search terms only."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from operation_router import spread
from operation_router_dense import label, restore_compact
from reader import load
from span_read import bag

LIMITS = (192, 384)
METHODS = ("previous", "terms", "expand")


def merge(ranked, options):
    new = ["u" + str(rows[j][0]) for j in range(3) for rows in options if len(rows) > j]
    return list(dict.fromkeys(ranked[:24] + new + ranked[24:]))


def vocabulary(bank):
    words = {k: {w for x in xs for w in bag(x[2])} for k, xs in bank.items()}
    freq = Counter(w for ws in words.values() for w in ws)
    idf = {w: math.log((len(bank) + 1) / (n + 0.5)) for w, n in freq.items()}
    return words, idf


def ranked_inputs(bank, group, x, words, idf):
    question = x["q"]
    query = bag(question)
    scores = {k: sum(idf[w] for w in sorted(query & ws)) for k, ws in words.items()}
    ranked = list(
        dict.fromkeys(
            group["reserve"]
            + group["recursive"]
            + sorted(bank, key=lambda k: -scores[k])
        )
    )
    text = " ".join([question] + x["lines"])
    extra = bag(text)
    weights = {
        w: 1 + min(5, int(idf[w])) + 6 * int(w in extra) for w in idf if len(w) > 2
    }
    return ranked, text, weights


def run(prior, lab):
    cases = load(lab / "cases.json")
    totals = []
    folder = lab / "packets"
    folder.mkdir(exist_ok=True)
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        assert sha(prior / "pool" / file) == r["pool"]
        pools = load(prior / "pool" / file)
        bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
        words, idf = vocabulary(bank)
        selected = {}
        for i, group in enumerate(pools, 1):
            name = f"{scope}-{i}"
            if name not in cases:
                continue
            x = cases[name]
            ranked, text, weights = ranked_inputs(bank, group, x, words, idf)
            for method, order in zip(
                METHODS[1:], (ranked, merge(ranked, x["options"])), strict=True
            ):
                for n in LIMITS:
                    size, ptr = spread(bank, order[:n], text, label, weights)
                    assert restore_compact(bank, ptr)[0] == size
                    selected[f"{name}_{method}_{n}"] = [order[:n], ptr]
                    totals.append(
                        {
                            "name": name,
                            "method": method,
                            "limit": n,
                            "chars": size,
                            "added": len(set(order[:n]) - set(ranked[:n])),
                        }
                    )
        (folder / file).write_text(json.dumps(selected, separators=(",", ":")))
    assert len(totals) == 936
    save(lab / "costs.csv", totals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
