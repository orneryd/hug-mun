"""Read blind questions and build time-local packets without consulting answer keys."""

import json
import math
import sys
from heapq import nlargest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from bridge import mass, retrieve
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import HEADER
from repeat import PREFIX, unpack
from source_inventory import arrangement, vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

MODES = ("direct", "flatDirect", "flat", "Pair")


def local(scores):
    """Neighbor evidence on both sides in report order, with a bounded lookahead."""

    def side(values):
        return max((s / (1 + 0.25 * j) for j, s in enumerate(values)), default=0.0)

    answer = []
    for i, x in enumerate(scores):
        left = side(reversed(scores[max(0, i - 6) : i]))
        right = side(scores[i + 1 : i + 7])
        answer.append(x + 0.25 * (left + right) + 0.6 * min(left, right))
    return answer


def priorities(index, sim, q):
    # Rank overlap and dense evidence separately. A low rank contributes little.
    want = keywords(q)
    literal = [
        mass(index.terms[k] & want, index.idf) / math.sqrt(12 + len(index.terms[k]))
        for k in index.bank
    ]
    base = [0.0] * len(literal)
    for channel, values in enumerate((sim, literal)):
        for r, i in enumerate(sorted(range(len(base)), key=lambda i: -values[i])):
            if not channel or values[i] > 0:
                base[i] += 20 / (20 + r)
    near = local(base)
    ids = set(nlargest(384, range(len(base)), key=base.__getitem__)) | set(
        nlargest(384, range(len(base)), key=near.__getitem__)
    )
    spans = {}
    anchors = {}
    for i in sorted(ids):
        k = index.keys[i]
        available = []
        for j, ws in enumerate(index.parts[k]):
            text = index.bank[k][j][2]
            if not text:
                continue
            available.append((mass(ws & want, index.idf) / math.sqrt(8 + len(ws)), j))
        if not available:
            continue
        spans[i] = sorted(available, key=lambda z: -z[0])
        for _, j in spans[i]:
            if len(index.bank[k][j][2]) <= 480:
                anchors[i] = (k, j)
                break
    proposals = []
    for i, anchor in anchors.items():
        for j in range(i + 1, i + 7):
            if j in anchors:
                pair = (anchor, anchors[j])
                proposals.append(((base[i] + base[j]) / (1 + 0.12 * (j - i - 1)), pair))
    pool = nlargest(24, proposals, key=lambda x: x[0])
    return base, near, spans, [p for _, p in pool]


def pack(index, spans, scores, pairs, order, limit=32000):
    bank = index.bank
    bonus = {}
    for pos, p in enumerate(order):
        for k, j in pairs[p]:
            bonus[k, j] = max(bonus.get((k, j), 0), 1 / (1 + pos))
    offers = []
    for i, terms in spans.items():
        k = index.keys[i]
        for rank, (overlap, j) in enumerate(terms):
            text = bank[k][j][2]
            cost = (1 + len(text) / 240) ** 0.45
            value = scores[i] * (1 + 0.4 * min(2, overlap) + 0.6 / (rank + 1))
            offers.append(((value + bonus.get((k, j), 0)) / cost, k, j))
    rows = []
    size = len(PREFIX)
    known = set()
    shown = set()
    for _, k, j in sorted(offers, key=lambda x: -x[0]):
        text = bank[k][j][2]
        price = 1 + (5 if text in known and len(text) > 5 else len(text))
        if size + price > limit:
            continue
        size += price
        known.add(text)
        shown.add((k, j))
        rows.append([k, j, 0, len(text)])
        if size >= limit - 1:
            break
    page = {"mode": "repeat", "new": [], "rows": arrangement(rows)}
    if not rows:
        # The repeat encoder emits an empty record for an empty list.
        page["mode"] = "lines"
        size = len(HEADER["lines"])
    assert unpack(bank, page)[0] == size <= limit
    return page, {
        "chars": size,
        "spans": len(rows),
        "reports": len({k for k, j in shown}),
        "intact": sum(a in shown and b in shown for a, b in pairs),
    }


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "next-question")
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, out, "index.csv", "action-index")
    graphs, _ = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    stats = []
    files = []
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            name = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            terms, idf = vocab(bank)
            index = SimpleNamespace(
                bank=bank,
                keys=list(bank),
                idx={k: i for i, k in enumerate(bank)},
                terms=terms,
                idf=idf,
                cues=load(out / "actions" / name),
                parts={k: [keywords(row[2]) for row in rs] for k, rs in bank.items()},
            )
            assert list(docs) == index.keys
            obs = load(out / "observations" / name)
            before = load(prior / "pack" / name)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            pages = {}
            for n, (item, sim) in enumerate(zip(qs, sims, strict=True)):
                key = f"{scope}-{n + 1}"
                q = item["question"]
                base, near, spans, pairs = priorities(
                    index, np.round(sim.astype(float), 6), q
                )
                found = retrieve(
                    execute,
                    index,
                    obs,
                    pairs,
                    q,
                    vec[len(bank) + n].tolist(),
                    lambda k, vec=vec, index=index: vec[index.idx[k]].tolist(),
                )
                row = {
                    "name": key,
                    "pairs": len(pairs),
                    "guided": int(bool(found["joint"])),
                    "plain": int(bool(found["flat"])),
                    "different": int(found["joint"] != found["flat"]),
                }
                pages[key] = {k: before[key][k] for k in ("linked", "source")}
                pages[key]["prior"] = before[key]["Pair"]
                for mode in MODES:
                    order = found["flat" if mode.startswith("flat") else "joint"]
                    layout, cost = pack(
                        index,
                        spans,
                        base if mode in ("direct", "flatDirect") else near,
                        pairs,
                        order,
                    )
                    row.update({mode + "_" + k: v for k, v in cost.items()})
                    pages[key][mode] = layout
                stats.append(row)
            path = folder / name
            path.write_text(json.dumps(pages, separators=(",", ":")))
            files.append(path)
            print(scope, flush=True)
    assert len(files) == 100 and len(stats) == 2000
    save(out / "paths.csv", stats)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
