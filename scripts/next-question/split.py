"""Question-time retrieval by distinctions between competing reports. No references."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from bridge import mass
from discover import graph
from fanout import search
from identity_slots_dates import verify
from measure import save, sha
from measured_spans import topics
from packet import bank_for, checks
from pages import add
from reader import load
from repeat import lengths
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix


def choose(rank, coverage):
    # One feature may separate many pairs. Cover new pairs before repeats.
    remaining = set().union(*(coverage[i] for i in rank))
    todo = list(rank)
    result = []
    while todo and remaining:
        i = max(todo, key=lambda pos: len(coverage[pos] & remaining))
        result.append(i)
        remaining -= coverage[i]
        todo.remove(i)
    return result + todo


def fields(text, actions, measures):
    values = {("action", x[2]) for x in actions}
    values.update(("reading", str(x[2]), str(x[3])) for x in measures)
    values.update(("word", word) for word in topics(text) if len(word) >= 5)
    return values


def candidates(bank, cues, obs, rows, q, sim, idf):
    seen = defaultdict(set)
    known = defaultdict(set)
    anchors = {}
    want = keywords(q)
    for k, j, a, b in rows:
        seen[k].add(j)
        text = bank[k][j][2]
        if a or b != len(text):
            continue
        known[k].update(fields(text, cues[k][j], obs[k][j]))
        if len(text) > 480:
            continue
        direct = mass(keywords(text) & want, idf)
        if k not in anchors or direct > anchors[k][0]:
            anchors[k] = (direct, j)

    def strength(k):
        return 4 * sim[k] + anchors[k][0] / 8

    reached = sorted(anchors, key=strength, reverse=True)[:48]
    pool = []
    for k in reached:
        _, a = anchors[k]
        for j, span in enumerate(bank[k]):
            if j in seen[k] or len(span[2]) > 480:
                continue
            ws = keywords(span[2])
            score = (
                strength(k)
                + mass(want & ws, idf) / math.sqrt(8 + len(ws))
                + 1 / (1 + abs(a - j))
            )
            pool.append((score, (k, a, j)))
    return [p for _, p in sorted(pool, key=lambda t: -t[0])[:24]], known


def contrasts(bank, cues, obs, pairs, known):
    # Distinction means a literal difference in this fixed source pool.
    reports = list(dict.fromkeys(k for k, _, _ in pairs))
    signatures = {
        k: set().union(
            *(fields(r[2], cues[k][j], obs[k][j]) for j, r in enumerate(bank[k]))
        )
        for k in reports
    }
    answer = []
    for k, _, j in pairs:
        hidden = fields(bank[k][j][2], cues[k][j], obs[k][j]) - known[k]
        pairs_cut = set()
        for other in reports:
            if k == other or not (known[k] & known[other]):
                continue
            if hidden - signatures[other]:
                pairs_cut.add(tuple(sorted((k, other))))
        answer.append(pairs_cut)
    return answer


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "clarify")
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, out, "index.csv", "action-index")
    graphs, _ = checks(notes)
    files = []
    stats = []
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
                layouts = {k: old[k] for k in ("linked", "source", "previous", "mixed")}
                rows = old["source"]["rows"]
                pairs, known = candidates(
                    bank,
                    index,
                    obs,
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
                cuts = contrasts(bank, index, obs, pairs, known)
                paths = [((k, a), (k, j)) for k, a, j in pairs]
                initial = lengths(bank, rows)
                stat = {
                    "name": key,
                    "offers": len(paths),
                    "joint": int(bool(rec["joint"])),
                    "flat": int(bool(rec["flat"])),
                    "splits": len(set().union(*cuts)),
                }
                for mode in ("similar", "plain", "flat", "Pair"):
                    rank = rec["flat" if mode in ("flat", "plain") else "joint"]
                    order = choose(rank, cuts) if mode in ("Pair", "flat") else rank
                    layouts[mode], fields_used = add(
                        bank, rows, {"pairs": paths, "joint": order}, False, initial
                    )
                    shown = {(k, j) for k, j, *_ in layouts[mode]["rows"]}
                    fields_used["separated"] = len(
                        set().union(*(cuts[z] for z in order if paths[z][1] in shown))
                    )
                    fields_used["changed_rank"] = int(order != rank)
                    stat.update({mode + "_" + k: v for k, v in fields_used.items()})
                stats.append(stat)
                data[key] = layouts
            path = folder / name
            path.write_text(json.dumps(data, separators=(",", ":")))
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
