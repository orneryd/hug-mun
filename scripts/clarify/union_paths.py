"""Two independent searches. Prioritize leads without asserting event identity."""

import json
import re
import sys
from itertools import zip_longest
from pathlib import Path

import numpy as np
from discover import graph
from fanout import search
from identity_slots_dates import verify
from measure import save, sha
from measured_spans import topics
from neighbors import proposals
from packet import bank_for, checks
from pages import add
from reader import load
from repeat import lengths
from source_inventory import vocab
from span_read import inputs
from window_pack import matrix

YEAR = re.compile(r"\b(?:19|20)\d{2}\b")


def related(bank, index, topic, pair):
    (k, i), (u, j) = pair
    left, right = bank[k][i][2], bank[u][j][2]
    a, b = set(YEAR.findall(left)), set(YEAR.findall(right))
    if a and b and a.isdisjoint(b):
        return False
    x, y = topics(left), topics(right)
    common = x & y
    shared = {r[2] for r in index[k][i]} & {r[2] for r in index[u][j]}
    return bool(
        (shared and (common or topic & (x | y))) or common & topic or len(common) >= 2
    )


def combine(bank, index, rows, q, cross, local, mode):
    channel = "flat" if mode == "flat" else "joint"
    shown = {(k, j): b - a == len(bank[k][j][2]) for k, j, a, b in rows}
    near = []
    for pos in local[channel]:
        k, i, j = local["pairs"][pos]
        if (k, i) not in shown:
            i, j = j, i
        if shown.get((k, i)) and (k, j) not in shown:
            near.append(((k, i), (k, j)))
    far = [tuple(map(tuple, cross["pairs"][pos])) for pos in cross[channel]]
    combined = []
    seen = set()
    for candidates in zip_longest(far, near):
        for p in candidates:
            if p and p[1] not in seen:
                assert shown[p[0]] and p[1] not in shown
                combined.append(p)
                seen.add(p[1])
    topic = topics(q)
    good = [i for i, p in enumerate(combined) if related(bank, index, topic, p)]
    order = list(range(len(combined)))
    if mode != "mixed":
        order = good + [i for i in order if i not in good]
    return {"pairs": combined, "joint": order}, len(good)


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "revision-groups")
    verify(notes, prior, "winners.csv", "revision-groups")
    verify(notes, prior, "index.csv", "action-index")
    verify(notes, prior, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    files = []
    costs = []
    folder = out / "pack"
    folder.mkdir()
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            name = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            index = load(prior / "actions" / name)
            obs = load(prior / "observations" / name)
            baseline = load(prior / "pack" / name)
            groups = load(prior / "paths" / name)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            _, idf = vocab(bank)
            idx = {k: i for i, k in enumerate(docs)}
            data = {}
            for i, (question, sim) in enumerate(zip(qs, sims, strict=True)):
                key = f"{scope}-{i + 1}"
                q = question["question"]
                old = baseline[key]
                layouts = {
                    "linked": old["linked"],
                    "source": old["source"],
                    "previous": old["Pair"],
                }
                rows = old["source"]["rows"]
                items = proposals(
                    bank,
                    rows,
                    q,
                    {k: round(float(sim[idx[k]]), 6) for k, *_ in rows},
                    idf,
                )
                local = search(
                    execute,
                    bank,
                    index,
                    obs,
                    items,
                    q,
                    vec[len(docs) + i].tolist(),
                    lambda k, vec=vec, idx=idx: vec[idx[k]].tolist(),
                )
                cross = groups[key]["group"]
                initial = lengths(bank, rows)
                assert add(bank, rows, cross, False, initial)[0] == old["Pair"]
                stat = {"name": key}
                for source, rec in (("near", local), ("cross", cross)):
                    stat[source + "_offers"] = len(rec["pairs"])
                    for rank in ("joint", "flat"):
                        stat[source + "_" + rank] = int(bool(rec[rank]))
                for mode in ("mixed", "flat", "Pair"):
                    offer, n = combine(bank, index, rows, q, cross, local, mode)
                    layouts[mode], fields = add(bank, rows, offer, False, initial)
                    fields.update(eligible=len(offer["pairs"]), related=n)
                    stat.update({mode + "_" + k: v for k, v in fields.items()})
                data[key] = layouts
                costs.append(stat)
            path = folder / name
            path.write_text(json.dumps(data, separators=(",", ":")))
            files.append(path)
            print(scope, flush=True)
    assert len(files) == 100 and len(costs) == 2000
    save(out / "paths.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
