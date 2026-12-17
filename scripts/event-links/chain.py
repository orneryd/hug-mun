"""Explore jump and full two-way traversals on frozen event chains."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from evaluate import OUT, links, prev, weave
from evaluate_ledger import prepare


def paths(before, n):
    after = {v: k for k, v in before.items()}
    if len(after) != len(before) or not all(0 <= v < k < n for k, v in before.items()):
        raise ValueError("fork, cycle or invalid position")
    paths = {}
    for i in range(n):
        if i in before:
            continue
        row = []
        p = i
        while p is not None:
            row.append(p)
            paths[p] = (row, len(row) - 1)
            p = after.get(p)
    return paths


def expand(rank, paths, method):
    if method == "seed":
        return rank

    def additions():
        if method == "ends":
            for p in rank:
                row, _ = paths[p]
                yield row[0]
                yield row[-1]
        elif method == "both":
            for step in range(1, max(len(paths[p][0]) for p in rank)):
                for p in rank:
                    row, i = paths[p]
                    for j in (i - step, i + step):
                        if 0 <= j < len(row):
                            yield row[j]
        else:
            raise ValueError(method)

    seen = set(rank)
    extra = [i for i in dict.fromkeys(additions()) if i not in seen]
    return list(weave(rank, extra))


def plans(s):
    data = json.loads((OUT / (s + ".json")).read_text())
    old = json.loads((OUT.parent / "ledger" / (s + ".json")).read_text())
    out = []
    for i, (f, _, arms, _, _) in enumerate(prepare(s)):
        g = data[i // 2]
        edges = links(g["events"], old[i // 2]["messages"])
        path = paths(edges, len(g["events"]))
        result = {}
        for base, rank in (
            ("event", g["queries"][i % 2]),
            ("mixed", arms["m3", "mini", 35]["matched"]),
        ):
            for method in ("seed", "ends", "both"):
                order = expand(rank, path, method)
                result[base, method] = (
                    prev.fit(order, f["costs"], 20000)
                    if base == "event"
                    else prev.candidates(f["costs"], f["lengths"], order)["early_rounds"]
                )
        out.append((g["scope"], result))
    return out


def main(dest):
    packed = {s: plans(s) for s in prev.SPLITS}
    counts = defaultdict(lambda: [0] * 6)
    details = []
    for s, rows in packed.items():
        for q, ((scope, choices), ref) in enumerate(
            zip(rows, prev.read(s, "references"), strict=True), 1
        ):
            if ref["ambiguous"]:
                continue
            assert scope == ref["thread"]
            for (base, method), selection in choices.items():
                hit, complete, _ = prev.score(ref["groups"], set(selection))
                prior = prev.score(ref["groups"], set(choices[base, "seed"]))[1]
                scores = [
                    1,
                    complete,
                    hit,
                    len(ref["groups"]),
                    int(complete > prior),
                    int(complete < prior),
                ]
                counts[s, base, method] = [
                    x + y for x, y in zip(counts[s, base, method], scores, strict=True)
                ]
                details.append(
                    {
                        "split": s,
                        "q": q,
                        "base": base,
                        "method": method,
                        "hits": hit,
                        "complete": complete,
                    }
                )
    prev.write(
        dest,
        "chains.csv",
        [
            {
                "split": s,
                "base": b,
                "method": m,
                "n": n,
                "complete": c,
                "hits": h,
                "groups": g,
                "wins": w,
                "losses": l,
            }
            for (s, b, m), (n, c, h, g, w, l) in counts.items()
        ],
    )
    prev.write(dest, "chain-questions.csv", details)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
