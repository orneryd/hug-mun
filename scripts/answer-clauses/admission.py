"""Compute typed evidence candidates before accessing task annotations."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from contained import DIRECT
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recurrence import inspect
from span_read import bag, inputs
from window_pack import matrix

from speech import analyze, best, center


def restricted(execute, docs, keys, a, position, question, vec, ranking, eligible):
    order = [position[k] for k in ranking["expanded"] if k in eligible]
    edges = [
        (position[u], position[v])
        for u, v in ranking["paths"]
        if u in eligible and v in eligible
    ]
    flat, guided, live = inspect(execute, docs, keys, a, question, vec, order, edges)
    assert set(guided) <= eligible and set(flat) <= eligible
    return {"flat": flat, "path": guided, "links": len(live)}


def decide(q, docs, ranking):
    why = {}
    choices = {}
    want = bag(q)
    for k in ranking["expanded"]:
        _, _, text, reply = docs[k]
        acts = analyze(text, reply)
        match = best(acts, want)
        if match is not None:
            choices[k] = [
                center(reply, match, want),
                match.start,
                match.stop,
                match.kind,
            ]
        why[k] = sorted({a.kind for a in acts})
    return choices, why


def unique(*lists):
    return list(dict.fromkeys(k for part in lists for k in part))


def orders(old, live, plan, width):
    keys = unique(old["joint"], old["flat"], old["expanded"])
    permitted = plan["chosen"]
    prior = [k for k in keys if k in permitted]
    ranked = unique(live["path"], live["flat"], prior)
    assert set(prior) == set(ranked) == set(permitted)
    return {
        "guided": keys[:width],
        "after": [k for k in keys[:width] if k in permitted],
        "before": prior[:width],
        "clause": prior[:width],
        "graph": ranked[:width],
    }


def run(s, notes, prior, topic, out):
    verify(notes, topic, "rank-seal.csv", "topic-return")
    verify(notes, topic, "seal.csv", "topic-return")
    folder = out / "routes"
    folder.mkdir()
    (out / "probe").symlink_to(prior / "base/graph/probe")
    seals = []
    stats = Counter()
    with graph(out) as execute:
        for scope, docs, blind, _ in inputs(s, notes):
            f = scope + ".json"
            rank = load(topic / "rank" / f)
            page = load(topic / "pack" / f)
            keys = list(docs)
            pos = {k: i for i, k in enumerate(keys)}
            result = {}
            with np.load(matrix(s, scope)) as data:
                a = data["a"]
            cache = {}
            for j, (query, old) in enumerate(zip(blind, rank, strict=True)):
                name = scope + "-" + str(j + 1)
                width = len(page[name]["orders"]["guided"])
                q = query["question"]
                chosen, roles = decide(q, docs, old)
                eligible = set(chosen)
                live = restricted(
                    execute, docs, keys, a, pos, q, a[len(keys) + j], old, eligible
                )
                order = orders(old, live, {"chosen": chosen}, width)
                assert order["guided"] == page[name]["orders"]["guided"]
                result[name] = {
                    "order": order,
                    "chosen": chosen,
                    "path": live["path"],
                    "roles": roles,
                }
                stats.update(
                    questions=1,
                    pool=len(roles),
                    eligible=len(eligible),
                    slots=width,
                    links=live["links"],
                    no_eligible=int(not eligible),
                    no_links=int(not live["links"]),
                    paths=int(bool(live["path"])),
                    flat_fallback=int(not live["path"] and bool(live["flat"])),
                    tail=int(len(unique(live["path"], live["flat"])) < len(eligible)),
                    reranked=int(order["clause"] != order["graph"]),
                    direct=int(bool(DIRECT.search(q))),
                )
                for k, v in roles.items():
                    cache.setdefault(k, v)
            for v in cache.values():
                stats.update(
                    distinct=1,
                    mixed=int(("answer" in v or "correct" in v) and len(v) > 1),
                )
                stats.update(v)
            path = folder / f
            path.write_text(json.dumps(result, separators=(",", ":")))
            seals.append({"file": "routes/" + f, "sha256": sha(path)})
            analyze.cache_clear()
            print(scope, flush=True)
    assert len(seals) == 100
    save(out / "routes.csv", [stats])
    save(out / "route-seal.csv", seals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
