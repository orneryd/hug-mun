"""Supplement a frozen page. The inverted index is per conversation."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from page import Reader

from relation import features

LIMIT = 192


def keys(x, frame):
    return [("term", t) for t in x[5]] + [
        ("action", a[2]) for a in frame["roles"].get("action", [])
    ]


def candidates(request, inv, values, frames, order):
    query = {("term", x) for x in request["terms"]}
    query.update(
        ("action", t[2]) for f in request["actions"] for t in f.get("action", [])
    )
    positions = {src: i for i, src in enumerate(order)}
    score = Counter()
    visited = 0
    for token in sorted(query):
        posting = inv.get(token, [])
        weight = math.log2((len(values) + 1) / (len(posting) + 1))
        for j in posting:
            visited += 1
            if positions[values[j][0]] >= 96:
                score[j] += weight
    for j in score:
        _, kind, act, when = features(request, values[j], frames[j])
        score[j] += 2 * kind + act + 2 * when
    return sorted(score, key=lambda j: (-score[j], positions[values[j][0]], j)), visited


def interleave(start, extra, fallback):
    ordered = list(start[:12])
    for j, k in enumerate(start[12:]):
        ordered.append(k)
        if j < len(extra):
            ordered.append(extra[j])
        if len(ordered) >= LIMIT:
            break
    return list(dict.fromkeys(ordered + extra[:LIMIT] + fallback[:LIMIT]))[:LIMIT]


def run(s, out):
    stats = Counter()
    target = out / "more"
    target.mkdir()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            k = graph["scope"]
            reader = Reader(s / "chain-reader-v1/final/chains", k)
            values = graph["values"]
            saved = json.loads((out / "bound" / (k + ".json")).read_text())
            frames = saved["frames"]
            inv = defaultdict(list)
            by_source = defaultdict(list)
            for j, (x, frame) in enumerate(zip(values, frames, strict=True)):
                by_source[x[0]].append(j)
                for token in keys(x, frame):
                    inv[token].append(j)
            answers = []
            for i, row in enumerate(saved["answers"]):
                order = [reader.keys[j] for j in reader.orders["walk"][i]]
                local = row["ranking"]["bound"]
                assert set(local) == {j for src in order[:96] for j in by_source[src]}
                outside = []
                for src in order[96:]:
                    outside.extend(by_source[src])
                    if len(outside) >= LIMIT:
                        break
                hits, visited = candidates(row["request"], inv, values, frames, order)
                control = (local + outside)[:LIMIT]
                arms = {
                    "continue_queue": control,
                    "next_reports": interleave(local, outside, outside),
                    "indexed": interleave(local, hits, outside),
                    "after_local": list(dict.fromkeys(local + hits[:LIMIT] + outside))[
                        :LIMIT
                    ],
                }
                assert all(
                    x[: min(len(local), 12)] == local[:12]
                    and len(set(x)) == len(x) == min(len(values), LIMIT)
                    for x in arms.values()
                )
                alerts = {
                    src: reader.challenges[src]
                    for src in {values[j][0] for j in arms["indexed"]}
                    if reader.challenges[src]
                }
                stats.update(
                    requests=1,
                    visited=visited,
                    candidates=len(hits),
                    empty=int(not hits),
                    challenged_sources=len(alerts),
                )
                answers.append({"arms": arms, "alerts": dict(sorted(alerts.items()))})
            (target / (k + ".json")).write_text(
                json.dumps(answers, separators=(",", ":"))
            )
    save(out / "lookup.csv", [dict(sorted(stats.items()))])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
