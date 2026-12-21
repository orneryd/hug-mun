"""Read native paths and prior pages without consulting scoring references."""

import json
import sys
from pathlib import Path

import numpy as np
from cursor import LIMITS
from dialogue_pack import chats
from pack_source import dump
from read_review import snapshot
from review import plan, required

from routes import SIZES, choices, fuse, index


def run(s, prior, out):
    dest = out / "pages"
    dest.mkdir(parents=True)
    n = s / "evidence-stop-v1/native"
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r, docs, parents, actions, disputes, fees = snapshot(s, scope, ts)

        def read(root, name=name):
            return json.loads((root / name).read_text())

        native = read(n / "returned")
        data = read(n / "input")
        assert r.keys == [x["id"] for x in data["reports"]]
        routes = index(r.keys, read(n / "groups"), native["paths"], actions)
        raw = read(s / "event-delivery-v1/warning/results")
        _, main = read(prior / "main/pages")
        follow = read(prior / "follow/pages")
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        packets = []
        for seq, first, base, page, q, answer in zip(
            ranks, raw, main, follow, data["questions"], native["answers"], strict=True
        ):
            users = [r.keys[j] for j in seq]
            assert set(answer["guided"]) <= set(users)
            reports = {
                r.keys[j]: [k for k in (r.keys[j], r.replies[j]) if k] for j in seq
            }
            rank = {k: i for i, u in enumerate(users) for k in reports[u]}
            assert rank.keys() == docs.keys()
            packet = {}
            for cap in map(str, LIMITS):
                old = first[cap]["notice"]
                seen = {k for k, _, span in old if not span}
                seen.update(base[cap]["ordinary"]["more"])
                seen.update(page[cap]["repair"]["add"])
                assert all(k in seen for k, *_ in old)
                held = required(seen, parents, disputes)
                assert all(set(c) <= seen for c in held)
                starts = [k for k in users if k in seen][:12]
                remaining = [k for k in users if any(x not in seen for x in reports[k])]
                paths = choices(routes, starts, q["text"], rank, set(remaining))
                runs = {}
                for arm, path in paths.items():
                    order = fuse(remaining, path)
                    extra = [k for u in order for k in reports[u] if k not in seen]
                    results = {
                        size: plan(
                            ({}, seen, held, [], {}),
                            rank,
                            parents,
                            disputes,
                            fees,
                            {},
                            "guided",
                            limit=size,
                            promote=extra,
                        )
                        for size in SIZES
                    }
                    runs[arm] = {"available": path, "results": results}
                packet[cap] = {"seen": sorted(seen), "starts": starts, "runs": runs}
            packets.append(packet)
        (dest / name).write_text(dump(packets))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
