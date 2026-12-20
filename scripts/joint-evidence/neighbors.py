"""Question-only discovery of adjacent evidence. No evaluation keys."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from bridge import mass
from discover import graph
from fanout import search
from identity_slots_dates import verify
from measure import save, sha
from measured_spans import topics
from packet import bank_for, checks
from reader import load
from repeat import lengths, unpack
from source_inventory import arrangement, vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix


def proposals(bank, rows, q, sim, idf):
    visible = {(k, j): b - a == len(bank[k][j][2]) for k, j, a, b in rows}
    assert len(visible) == len(rows)
    want = topics(q)
    scores = {}
    for k, j in visible:
        for a in (j - 1, j):
            b = a + 1
            if (
                a < 0
                or b >= len(bank[k])
                or (visible.get((k, a)) and visible.get((k, b)))
            ):
                continue
            x, y = bank[k][a][2], bank[k][b][2]
            if max(len(x), len(y)) > 480:
                continue
            wx, wy = keywords(x), keywords(y)
            score = mass(want & (wx | wy), idf) / math.sqrt(8 + len(wx | wy))
            scores[k, a, b] = score + 4 * sim[k] + 0.10 * min(3, len(wx & wy))
    return sorted(scores, key=scores.get, reverse=True)[:24]


def pack(bank, rows, rec, mode, limit=32000):
    short, _, plain = lengths(bank, rows)
    compress = short < plain
    size = min(short, plain)
    kept = {(k, j): [k, j, a, b] for k, j, a, b in rows}
    counts = Counter(bank[k][j][2][a:b] for k, j, a, b in rows)
    added = restored = used = 0
    for idx in rec["flat" if mode == "flat" else "joint"]:
        k, i, j = rec["pairs"][idx]
        changes = []
        for n in [i, j]:
            full = bank[k][n][2]
            prior = kept.get((k, n))
            if prior and prior[2:] == [0, len(full)]:
                continue
            changes.append((n, full, full[slice(*prior[2:])] if prior else None))
        if not changes or (
            mode == "missing" and any(x[2] is not None for x in changes)
        ):
            continue
        delta = Counter()
        cost = 0
        for n, text, old in changes:
            if old is not None:
                delta[old] -= 1
                cost -= 1 + (
                    5
                    if compress and counts[old] + delta[old] > 0 and len(old) > 5
                    else len(old)
                )
            cost += 1 + (
                5
                if compress and counts[text] + delta[text] > 0 and len(text) > 5
                else len(text)
            )
            delta[text] += 1
        if size + cost > limit:
            continue
        for n, text, old in changes:
            kept[k, n] = [k, n, 0, len(text)]
            restored += int(old is not None)
            added += int(old is None)
        counts.update(delta)
        size += cost
        used += 1
    assert all(kept[k, j][2] <= a < b <= kept[k, j][3] for k, j, a, b in rows)
    page = {
        "mode": "repeat" if compress else "lines",
        "new": [],
        "rows": arrangement(list(kept.values())),
    }
    assert size <= limit and unpack(bank, page)[0] == size
    return page, {"used": used, "chars": size, "added": added, "restored": restored}


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "revision-groups")
    verify(notes, out, "index.csv", "action-index")
    verify(notes, out, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    files = []
    costs = []
    folder = out / "pack"
    folder.mkdir()
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            name = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            index = load(out / "actions" / name)
            obs = load(out / "observations" / name)
            baseline = load(prior / "pack" / name)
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
                pairs = proposals(
                    bank,
                    rows,
                    q,
                    {k: round(float(sim[idx[k]]), 6) for k, *_ in rows},
                    idf,
                )
                rec = search(
                    execute,
                    bank,
                    index,
                    obs,
                    pairs,
                    q,
                    vec[len(docs) + i].tolist(),
                    lambda k, vec=vec, idx=idx: vec[idx[k]].tolist(),
                )
                stat = {
                    "name": key,
                    "offers": len(pairs),
                    "joint": int(bool(rec["joint"])),
                    "flat": int(bool(rec["flat"])),
                    "changed_first": int(rec["joint"][:1] != rec["flat"][:1]),
                }
                for mode in ("missing", "flat", "Pair"):
                    layouts[mode], fields = pack(bank, rows, rec, mode)
                    stat.update({mode + "_" + k: v for k, v in fields.items()})
                costs.append(stat)
                data[key] = layouts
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
