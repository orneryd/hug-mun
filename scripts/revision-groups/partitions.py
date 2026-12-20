"""Group observations only on agreement across a common, nonempty set of histories."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from action_windows_tracks import worlds
from identity_slots_dates import verify
from measure import save, sha
from witness import conflicts, domains, inputs, mask


def group(paths, ids):
    signatures = defaultdict(list)
    n = 0
    for x in paths:
        n += 1
        if signatures and x.keys() != signatures.keys():
            raise ValueError("inconsistent report scope")
        for i, v in x.items():
            signatures[i].append(v[0])
    if not n:
        raise ValueError("no feasible history")
    labels = {}
    result = []
    for i, column in sorted(signatures.items(), key=lambda x: ids[x[0]]):
        key = tuple(column)
        name = ids[i]
        result.append(
            {
                "id": name,
                "group": labels.setdefault(key, name),
                "names": " ".join(sorted(set(column))),
            }
        )
    return n, result


def run(s, notes, out):
    verify(notes, out, "vehicle-seal.csv", "report-bridge")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    ids = {i: r["id"] for i, r in items.items()}
    times = [r["received"] for r in items.values()]
    assert times == sorted(set(times))
    bad = conflicts(items, roads, out / "vehicles/native", out)
    base = [a for a in spec["anchors"] if a[-1] <= min(times)]
    data = []

    def snapshot(cut, kind, i, trial):
        n, rows = group(worlds(domains(trial, base, roads, cut), bad, 0), ids)
        for row in rows:
            k = key[row["id"]]
            row["pattern"] = trial[k]["pattern"]
            row["received"] = items[k]["received"]
            row["lo"] = items[k]["lo"]
            row["hi"] = items[k]["hi"]
            row["place"] = items[k]["place"]
        data.append(
            {
                "tick": cut,
                "change": kind,
                "report": ids[i],
                "worlds": n,
                "members": rows,
            }
        )

    key = {v: k for k, v in ids.items()}
    for i, r in items.items():
        snapshot(r["received"], "receipt", i, items)
    tick = max(times)
    for i, r in items.items():
        if not r["pattern"].strip("?"):
            continue
        copy = dict(items)
        copy[i] = {**r, "pattern": "?" * len(r["pattern"])}
        snapshot(tick + 1, "withdraw", i, copy)
        snapshot(tick + 2, "restore", i, items)
        tick += 2
    assert len(data) > len(ids)
    sources = {k: texts[i]["text"] for i, k in ids.items()}
    (out / "revisions.json").write_text(
        json.dumps({"revisions": data, "sources": sources}, sort_keys=True)
    )
    save(
        out / "revision-seal.csv",
        [{"file": "revisions.json", "sha256": sha(out / "revisions.json")}],
    )
    print(len(data), sum(len(x["members"]) for x in data))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
