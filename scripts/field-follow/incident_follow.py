"""Read conditional and open directions as alternatives. Keep undated evidence separate."""

import json
import sys
from collections import Counter
from pathlib import Path

from examples import NOTES
from fill_positions import compare
from measure import save
from reports import sign, table

from follow import extend


def propose(native):
    root = native / "control"
    slots = {
        (r["stage"], r["id"]): r
        for r in json.loads((root / "fiction/slots.json").read_text())
        if r["origin"] == r["id"]
    }
    colors = json.loads((root / "colors.json").read_text())
    raw = table(NOTES / "reports.csv")
    for r in json.loads((root / "fiction/partition.json").read_text()):
        stage, src = r["stage"], r["source"]
        assert r["decision"] is None

        def order(x):
            return int(raw[x[0]]["received"]), x[0], x[1]

        firm = sorted(map(tuple, r["conditional"]), key=order)
        rest = sorted(map(tuple, r["open"]), key=order)
        initial = firm[:2]
        queue = sorted(firm[2:] + rest, key=order)
        assert len(set(initial + queue)) == len(initial + queue)
        assert {x[0] for x in initial + queue}.isdisjoint(x[0] for x in r["no_clock"])
        front = []
        for x in queue:
            a, b = slots[stage, src], slots[stage, x[0]]
            shared, conflict, _ = compare(a["pattern"], b["pattern"])
            shade = {v["value"] for v in colors[src]} & {
                v["value"] for v in colors[x[0]]
            }
            if not conflict and (shared or shade):
                front.append((x, len(shared), bool(shade)))
        front = [x for x, _, _ in sorted(front, key=lambda x: (-x[1], -x[2]))]
        yield {
            "stage": stage,
            "source": src,
            "conditional": firm,
            "open": rest,
            "undated": r["no_clock"],
            "decision": None,
            "reads": {
                "continue": initial + queue[:2],
                "graph": extend(initial, queue, front, 2, False),
                "alternate": extend(initial, queue, front, 2, True),
            },
            "front": len(front),
        }


def run(native, out):
    path = out / "incidents.json"
    path.write_text(json.dumps(list(propose(native)), sort_keys=True))
    keys = table(NOTES / "routes-key.csv")
    reports = table(NOTES / "reports.csv")
    counts = {}
    for r in json.loads(path.read_text()):
        a = keys[r["source"]]
        ta = int(a["minute"])
        want = set()
        for k, b in keys.items():
            if b["origin"] != k or (
                r["stage"] == "arrival"
                and int(reports[k]["received"]) > int(reports[r["source"]]["received"])
            ):
                continue
            tb = int(b["minute"])
            if a["entity"] == b["entity"] and min(ta, tb) >= 0 and ta != tb:
                want.add((k, sign(tb - ta)))
        for arm, pairs in r["reads"].items():
            got = set(map(tuple, pairs))
            assert len(got) == len(pairs) == len(r["reads"]["continue"])
            c = counts.setdefault((r["stage"], arm), Counter())
            c.update(
                requests=1,
                needed=len(want),
                hits=len(got & want),
                extras=len(got - want),
                complete=int(want <= got),
                exact=int(want == got),
                exact_nonempty=int(bool(want) and want == got),
                empty_target=int(not want),
                empty_front=int(not r["front"]),
                undated=len(r["undated"]),
                slots=len(got),
            )
    save(
        out / "incidents.csv",
        [dict(stage=s, arm=a, **v) for (s, a), v in counts.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
