"""Read the native candidate graph without reference labels. Preserve source alternatives."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from bound_search import rank
from field_view import FieldReader
from measure import save
from parent_rank import rr
from search_chain import permute

from glossary import Register, outer

ARMS = ("walk", "all_names", "enclosing", "extra")


def weights(register, hits, index, groups):
    scores = {}
    direct = set()
    neighbor = set()
    for name in sorted({h[0] for h in hits}):
        candidates = register.positions[name]
        strength = 1 / math.sqrt(len(candidates))
        for src in candidates:
            i = index[src]
            direct.add(i)
            scores[i] = max(scores.get(i, 0), strength)
            for j in (i - 1, i + 1):
                if 0 <= j < len(groups) and groups[j] == groups[i]:
                    scores[j] = max(scores.get(j, 0), strength / 2)
                    neighbor.add(j)
    return scores, direct, neighbor - direct


def reorder(walk, scores, direct, neighbors):
    priority = rr(walk)
    for i, w in scores.items():
        priority[i] *= 1 + w
    new = permute(walk[:24], walk[np.argsort(-priority[walk], kind="stable")])
    follow = [i for group in (direct, neighbors) for i in walk if i in group]
    added = permute([*walk[:96], *follow], walk)
    # After 24 follow-ups the remaining candidates return to their walk order.
    extra = permute(added[:120], walk)
    return new, extra


def run(s, graph, out):
    dest = out / "orders"
    dest.mkdir()
    counts = defaultdict(Counter)
    inventory = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            r = FieldReader(s / "chain-reader-v1/final/chains", g)
            raw = json.loads((graph / "input" / file).read_text())
            data = json.loads((graph / "projected" / file).read_text())
            assert (
                data["answers"]
                == json.loads((s / "mention-units-v1/projected" / file).read_text())[
                    "answers"
                ]
            )
            records = {x["id"]: x["text"] for x in raw["reports"]}
            assert list(records) == r.keys
            register = Register(records, data["rows"])
            inventory.update(
                histories=1,
                reports=len(records),
                recognized=len(data["rows"]),
                names=len(register.raw),
                codes=sum(p[3] == "code" for v in register.raw.values() for p in v),
                multi_address=sum(len(v) > 1 for v in register.positions.values()),
                addresses=sum(map(len, register.positions.values())),
            )
            index = {src: i for i, src in enumerate(r.keys)}
            groups = [r.episode[x] for x in r.keys]
            old = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
            for name in ARMS[1:]:
                r.orders[name] = np.empty_like(r.orders["walk"])
            traces = []
            for qi, (q, a) in enumerate(
                zip(raw["questions"], old["answers"], strict=True)
            ):
                walk = r.orders["walk"][qi]
                hits = register.find(q["text"])
                keep = outer(hits)
                fields = {"walk": a["ranking"]["bound"]}
                paths = {}
                for name, selected in (("all_names", hits), ("enclosing", keep)):
                    scored, direct, neighbors = weights(
                        register, selected, index, groups
                    )
                    order, next_page = reorder(walk, scored, direct, neighbors)
                    r.orders[name][qi] = order
                    if name == "enclosing":
                        r.orders["extra"][qi] = next_page
                    assert np.array_equal(
                        np.sort(order), np.arange(len(walk))
                    ) and np.array_equal(walk[:24], order[:24])
                    if not direct:
                        assert np.array_equal(walk, order) and np.array_equal(
                            walk, next_page
                        )
                    changed = int(set(order[:96]) != set(walk[:96]))
                    rows = r.fetch(qi, count=96, arm=name)
                    fields[name] = (
                        fields["walk"]
                        if np.array_equal(order[:96], walk[:96])
                        else rank(a["request"], rows, g["values"], old["frames"])[
                            "ranking"
                        ]["bound"]
                    )
                    counts[name].update(
                        total=1,
                        no_path=int(not direct),
                        mentions=len(selected),
                        reports=len(direct),
                        neighbors=len(neighbors),
                        changed=changed,
                        with_nested=int(len(keep) < len(hits)),
                        ambiguous=int(
                            any(len(register.positions[h[0]]) > 1 for h in selected)
                        ),
                        new_direct=len(direct - set(walk[:96])),
                        new_neighbors=len(neighbors - set(walk[:96])),
                    )
                    paths[name] = {
                        "direct": sorted(direct),
                        "adjacent": sorted(neighbors),
                    }
                fields["extra"] = fields["walk"]
                assert np.array_equal(walk[:96], next_page[:96]) and np.array_equal(
                    np.sort(next_page), np.arange(len(walk))
                )
                traces.append(
                    {
                        "fields": fields,
                        "spans": hits,
                        "preferred": keep,
                        "paths": paths,
                        "decision": None,
                    }
                )
            assert len(traces) == 20
            (dest / file).write_text(json.dumps(traces, separators=(",", ":")))
            (dest / (k + ".names")).write_text(
                json.dumps(
                    {"origins": register.raw, "pointers": register.positions},
                    separators=(",", ":"),
                )
            )
            np.savez(dest / (k + ".npz"), **{a: r.orders[a] for a in ARMS})
            print(k, flush=True)
    assert inventory["histories"] == 100 and all(
        x["total"] == 2000 for x in counts.values()
    )
    save(out / "flow.csv", [dict(arm=n, **v) for n, v in counts.items()])
    save(out / "inventory.csv", [dict(inventory)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
