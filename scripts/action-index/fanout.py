"""Enumerate alternate destinations before guided search. No rubric inputs."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from activity import annotate, family, roles
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from measured_spans import topics
from packet import bank_for, checks
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

from action_bank import actions, mentions


def offers(bank, index, obs, links, rows, q, idf, priority):
    seen = defaultdict(set)
    for k, j, _, _ in rows:
        seen[k].add(j)
    cues = {v[2] for v in mentions(q)}
    want = topics(q)
    need = roles(q)

    def weight(terms):
        return sum(idf.get(t, 1) for t in sorted(want.intersection(terms)))

    best = []
    for k, shown in seen.items():
        if len(shown) == len(bank[k]):
            continue
        related = defaultdict(list)
        for a, b, kind, _ in links[k]:
            if (a in shown) != (b in shown):
                dest, anchor = (a, b) if b in shown else (b, a)
                related[dest].append(anchor)
        pool = []
        for j, (_, _, text, *_) in enumerate(bank[k]):
            if j in shown or len(text) > 480:
                continue
            terms = index[k][j]
            values = obs[k][j]
            if not terms and not values:
                continue
            matching = {r[2] for r in terms} & cues
            units = {family(r[2]) for r in values}
            direct = weight(keywords(text))
            local = max([weight(r[4]) for r in terms + values], default=0)
            candidates = related[j] or shown
            valid = [i for i in candidates if len(bank[k][i][2]) <= 480]
            if not valid:
                continue
            a = min(valid, key=lambda i: (abs(i - j), i))
            nearby = weight(keywords(bank[k][a][2]))
            needed = bool(units & need)
            if not (nearby or direct or matching or needed or values):
                continue
            strength = (
                2 * direct
                + local
                + 0.65 * nearby
                + 4 * len(matching)
                + 3 * needed
                + int(bool(related[j]))
                + 0.25 * bool(values)
            )
            strength = (strength + max(0, priority[k]) * 3) / (1 + len(text) / 480)
            only_suffix = not values and all(t[3] == "suffix" for t in terms)
            pool.append(
                (
                    -strength,
                    int(k[1:]),
                    j,
                    [k, a, j, int(only_suffix), int(bool(related[j]))],
                )
            )
        best.extend(sorted(pool)[:3])
    return [x[-1] for x in sorted(best)[:24]]


def search(execute, bank, index, obs, pairs, q, qvec, vector):
    if not pairs:
        return {"pairs": [], "joint": [], "flat": [], "annotations": 0}
    coords = sorted(
        {(k, j) for k, a, b, *_ in pairs for j in (a, b)},
        key=lambda x: (int(x[0][1:]), x[1]),
    )
    ids = {p: f"a{i}" for i, p in enumerate(coords, 1)}
    edges = [[ids[k, max(a, b)], ids[k, min(a, b)]] for k, a, b, *_ in pairs]
    assert len(set(map(tuple, edges))) == len(edges)
    act = {ids[k, j]: r for k, j in coords if (r := actions(bank, index, k, j))}
    ev = {ids[k, j]: r for k, j in coords if (r := annotate(bank, obs, k, j))}
    request = {
        "Inspect": True,
        "Query": q,
        "Vector": qvec,
        "Cut": len(coords),
        "Reports": [
            {"ID": ids[k, j], "Text": bank[k][j][2], "Vector": vector(k), "Turn": i}
            for i, (k, j) in enumerate(coords, 1)
        ],
        "Actions": act,
        "Evidence": ev,
        "Links": edges,
    }
    result = execute(request)
    assert result.get("Live", []) == edges
    assert result["Checked"] == int(bool(result["Joint"]))

    def order(hits):
        pos = {x: i for i, x in enumerate(hits)}

        def rank(i):
            x, y = edges[i]
            # Prefer paths with two ranked ends, then the earlier combined positions.
            return (
                sum(z not in pos for z in (x, y)),
                pos.get(x, 100) + pos.get(y, 100),
                i,
            )

        return sorted(range(len(edges)), key=rank) if hits else []

    joint = order(result["Joint"])
    if joint:
        assert edges[joint[0]] == result["Joint"][:2]
    return {
        "pairs": pairs,
        "joint": joint,
        "flat": order(result["Flat"]),
        "annotations": sum(map(len, act.values())),
    }


def run(s, notes, prior, previous, out):
    verify(notes, out, "index.csv", "action-index")
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    verify(notes, previous / "extra", "seal.csv", "source-space/extra")
    graphs, _ = checks(notes)
    folder = out / "paths"
    folder.mkdir()
    seals = []
    stats = Counter()
    with graph(out / "graph") as execute:
        for scope, docs, questions, sims in inputs(s, notes):
            name = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            index = load(out / "actions" / name)
            obs = load(out / "observations" / name)
            links = load(prior / "links" / name)
            before = load(previous / "extra/pack" / name)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            _, idf = vocab(bank)
            idx = {k: i for i, k in enumerate(docs)}
            result = {}
            for i, (question, sim) in enumerate(zip(questions, sims, strict=True)):
                key = f"{scope}-{i + 1}"
                q = question["question"]
                rows = before[key]["Pair"]["rows"]
                priority = {
                    k: round(float(sim[idx[k]]), 6) for k in {r[0] for r in rows}
                }
                pairs = offers(bank, index, obs, links, rows, q, idf, priority)
                item = search(
                    execute,
                    bank,
                    index,
                    obs,
                    pairs,
                    q,
                    vec[len(docs) + i].tolist(),
                    lambda k, vec=vec, idx=idx: vec[idx[k]].tolist(),
                )
                result[key] = item
                stats["questions"] += 1
                stats["searched"] += bool(pairs)
                stats["live"] += len(pairs)
                stats["annotated"] += item["annotations"]
                stats["guided"] += bool(item["joint"])
                stats["flat"] += bool(item["flat"])
                stats["multiple"] += len(pairs) > len({p[0] for p in pairs})
                stats["shared_anchor"] += len(pairs) > len(
                    {tuple(p[:2]) for p in pairs}
                )
                stats["changed_first"] += bool(
                    item["joint"]
                    and item["flat"]
                    and item["joint"][0] != item["flat"][0]
                )
            path = folder / name
            path.write_text(json.dumps(result, separators=(",", ":")))
            seals.append({"file": str(path.relative_to(out)), "sha256": sha(path)})
            print(scope, flush=True)
    assert len(seals) == 100 and stats["questions"] == 2000
    save(out / "search.csv", [dict(stats)])
    save(out / "winners.csv", seals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
