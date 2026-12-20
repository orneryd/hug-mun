"""Question-only routing and isolated graph checks before any scoring."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from acquire import GENERIC, build_index, frame, signals
from bridge import mass, retrieve
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix


def route(idx, obs, state, want, keys):
    anchors = state[4]
    eligible = sorted(
        {a for v in anchors.values() for a in v}, key=lambda a: (idx.idx[a[0]], a[1])
    )
    rows = []
    paths = []
    for k in keys:
        ideas = []
        for j, ws in enumerate(idx.parts[k]):
            text = idx.bank[k][j][2]
            if not ws or idx.h.roles[k][j] == "code" or len(text) > 480:
                continue
            merit = (
                mass(ws & want, idx.idf)
                + 1.0 / (1 + j)
                + 0.6 * bool(idx.cues[k][j])
                + 0.4 * bool(obs[k][j])
            ) / math.sqrt(8 + len(ws))
            ideas.append((merit, -j))
        if not ideas:
            continue
        j = -max(ideas)[1]
        rows.append((k, j))
        if len(paths) >= 24:
            continue
        terms = idx.parts[k][j]
        matches = {}
        for w in sorted(terms & anchors.keys()):
            for a in anchors[w][:12]:
                matches[a] = matches.get(a, 0) + idx.idf[w] * (2 if w in want else 1)
        proposals = []
        for a in sorted(matches, key=lambda a: -matches[a])[:4]:
            u, i = a
            overlap = terms & idx.parts[u][i]
            if not (overlap & want or len(overlap) > 1):
                continue
            if idx.bank[k][j][2] == idx.bank[u][i][2]:
                continue
            extra = signals(idx, obs, k, j) - signals(idx, obs, u, i)
            proposals.append((bool(extra), matches[a], a))
        if proposals:
            extra, _, a = max(proposals)
            paths.append((a, (k, j), "new" if extra else "topic"))
        elif eligible:
            a = min(eligible, key=lambda a: abs(idx.idx[k] - idx.idx[a[0]]))
            if abs(idx.idx[k] - idx.idx[a[0]]) <= 2:
                paths.append((a, (k, j), "nearby"))
    return rows, paths


def run(s, notes, base, prev, out):
    verify(notes, prev, "pool-seal.csv", "evidence-gaps")
    pools = load(prev / "candidates.json")
    for f, study in [
        ("seal", "chain-gaps"),
        ("index", "action-index"),
        ("inventory", "measure-paths"),
    ]:
        verify(notes, base, f + ".csv", study)
    graphs, _ = checks(notes)
    for f in ("observations", "inventory.csv"):
        (out / f).symlink_to(base / f)
    (out / "graph").mkdir()
    (out / "graph/probe").symlink_to(base / "graph/probe")
    results = {}
    with graph(out / "graph") as execute:
        for scope, docs, qs, _ in inputs(s, notes):
            fn = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            idx = build_index(bank, load(base / "actions" / fn))
            obs = load(base / "observations" / fn)
            assert list(docs) == idx.keys
            old = load(base / "pack" / fn)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            for n, item in enumerate(qs):
                name = f"{scope}-{n + 1}"
                held, _flag, lists = pools.pop(name)
                q = item["question"]
                want = keywords(q) - GENERIC
                state = frame(idx, obs, old[name]["prior"], want)
                assert sorted(state[5]) == held
                results[name] = {}
                for arm in ("hybrid", "blend"):
                    keys = lists[arm]
                    assert not set(keys) & state[5]
                    rows, paths = route(idx, obs, state, want, keys)
                    ranks = retrieve(
                        execute,
                        idx,
                        obs,
                        [(a, b) for a, b, _ in paths],
                        q,
                        vec[len(bank) + n].tolist(),
                        lambda k, idx=idx, vec=vec: vec[idx.idx[k]].tolist(),
                    )
                    results[name][arm] = {
                        "rows": rows,
                        "paths": paths,
                        "slots": {k: idx.idx[k] * 24 // len(bank) for k in keys},
                        "joint": ranks["joint"],
                        "flat": ranks["flat"],
                    }
            print(scope, flush=True)
    assert not pools and len(results) == 2000
    p = out / "offers.json"
    p.write_text(json.dumps(results, separators=(",", ":")))
    save(out / "offers-seal.csv", [{"file": p.name, "sha256": sha(p)}])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
