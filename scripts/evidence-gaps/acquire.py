"""Preserve independent sources. Ask the graph for complementary passages."""

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from bridge import mass, retrieve
from build import CONTROLS, GENERIC, build_index
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from protect import trim
from reader import load
from reading import CAUTION
from repeat import unpack
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

ARMS = ("independent", "proposal", "flat", "Pair")
NAME = re.compile(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)+\b")
REVISION = re.compile(
    r"\b(?:actually|instead|cancelled|corrected|rescheduled|changed|replaced|updated|formerly|previously|originally)\b",
    re.IGNORECASE,
)


def signals(idx, obs, k, j):
    t = idx.bank[k][j][2]
    return (
        {("action", r[2]) for r in idx.cues[k][j]}
        | {("participant", m[0]) for m in NAME.finditer(t)}
        | {("value", str(r[3])) for r in obs[k][j]}
        | {("revision", m[0].lower()) for m in REVISION.finditer(t)}
    )


def frame(idx, obs, old, want):
    pool = {(k, j): [k, j, l, r] for k, j, l, r in old["rows"]}
    assert len(pool) == len(old["rows"])
    txt = {a: idx.bank[k][j][2][l:r] for a, (k, j, l, r) in pool.items()}
    best = {}
    fixed = set()
    merit = {}
    for a, t in txt.items():
        k, j = a
        terms = idx.parts[k][j]
        overlap = terms & want
        val = (mass(overlap, idx.idf) + 0.25 * len(terms) + 1 / (1 + j)) / math.sqrt(
            8 + len(t)
        )
        if idx.h.roles[k][j] == "code":
            val *= 0.02
        merit[a] = val
        if overlap or obs[k][j] or CAUTION.search(t) or REVISION.search(t):
            fixed.add(a)
        if k not in best or val > merit[best[k]]:
            best[k] = a
    fixed.update(best.values())
    anchors = defaultdict(list)
    for k, j in sorted(fixed):
        if (
            pool[k, j][2:] != [0, len(idx.bank[k][j][2])]
            or len(txt[k, j]) > 480
            or idx.h.roles[k][j] == "code"
        ):
            continue
        for w in sorted(idx.parts[k][j]):
            anchors[w].append((k, j))
    return (
        pool,
        txt,
        fixed,
        sorted(pool, key=lambda a: (merit[a], a)),
        anchors,
        set(best),
    )


def candidates(idx, obs, want, sim, anchors, held, trace=None):
    outside = [k for k in idx.keys if k not in held]
    weights = defaultdict(float)
    for channel in (
        sorted(outside, key=lambda k: -sim[idx.idx[k]]),
        sorted(
            (k for k in outside if idx.terms[k] & want),
            key=lambda k: (
                -mass(idx.terms[k] & want, idx.idf) / math.sqrt(len(idx.terms[k]) + 8)
            ),
        ),
    ):
        for rank, k in enumerate(channel):
            weights[k] += 30 / (30 + rank)
    additions = []
    proposals = []
    shortlist = sorted(outside, key=lambda k: -weights[k])[:96]
    for k in shortlist:
        eligible = []
        for j, terms in enumerate(idx.parts[k]):
            if not terms or idx.h.roles[k][j] == "code" or len(idx.bank[k][j][2]) > 480:
                continue
            v = (1 + mass(terms & want, idx.idf) + 1 / (j + 1)) / math.sqrt(
                8 + len(terms)
            )
            eligible.append((v, -j))
        if not eligible:
            continue
        value, neg = max(eligible)
        additions.append((weights[k] * (1 + value), (k, -neg)))
        best = None
        for v, nj in sorted(eligible, reverse=True)[:4]:
            j = -nj
            terms = idx.parts[k][j]
            # Only bounded postings. A repeated topic is not independent corroboration.
            matches = defaultdict(float)
            for w in sorted(terms & anchors.keys()):
                for a in anchors[w][:12]:
                    matches[a] += idx.idf[w] * (2 if w in want else 1)
            dest = signals(idx, obs, k, j)
            for a in sorted(matches, key=lambda a: -matches[a])[:3]:
                u, i = a
                common = terms & idx.parts[u][i]
                if not (common & want or len(common) >= 2):
                    continue
                if idx.bank[k][j][2] == idx.bank[u][i][2]:
                    continue
                delta = dest - signals(idx, obs, u, i)
                if not delta:
                    continue
                score = (
                    weights[k] * (1 + v) * (1 + matches[a]) / math.sqrt(8 + len(terms))
                )
                offer = (score, (a, (k, j)), tuple(sorted({kind for kind, _ in delta})))
                if best is None or offer > best:
                    best = offer
        if best:
            proposals.append(best)
    if trace is not None:
        trace.update(
            pool=set(shortlist),
            eligible={a[0] for _, a in additions},
            linked={p[1][0] for _, p, _ in proposals},
        )
    return [a for _, a in sorted(additions, reverse=True)[:24]], sorted(
        proposals, reverse=True
    )[:24]


def pack(bank, frame, selected, old):
    pool, txt, fixed, ranking, _, held = frame
    pool = pool.copy()
    txt = txt.copy()
    for k, j in selected:
        assert k not in held
        txt[k, j] = bank[k][j][2]
        pool[k, j] = [k, j, 0, len(txt[k, j])]
    result = trim(pool, txt, ranking, fixed | set(selected), held, 32000)
    if result is None:
        return None
    page, size = result
    if not selected:
        page = old
        size = unpack(bank, old)[0]
    return page, size


def run(s, notes, base, out):
    for f, study in [
        ("seal", "chain-gaps"),
        ("index", "action-index"),
        ("inventory", "measure-paths"),
    ]:
        verify(notes, base, f + ".csv", study)
    graphs, _ = checks(notes)
    for f in ("observations", "inventory.csv"):
        (out / f).symlink_to(base / f)
    (out / "pack").mkdir()
    (out / "graph").mkdir()
    (out / "graph/probe").symlink_to(base / "graph/probe")
    stats = []
    files = []
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            fn = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            idx = build_index(bank, load(base / "actions" / fn))
            obs = load(base / "observations" / fn)
            assert list(docs) == idx.keys
            before = load(base / "pack" / fn)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            pages = {}
            for n, (item, sim) in enumerate(zip(qs, sims, strict=True)):
                name = f"{scope}-{n + 1}"
                q = item["question"]
                want = keywords(q) - GENERIC
                pages[name] = {m: before[name][m] for m in CONTROLS}
                old = before[name]["prior"]
                state = frame(idx, obs, old, want)
                independent, offers = candidates(
                    idx, obs, want, np.round(sim.astype(float), 6), state[4], state[5]
                )
                edges = [p for _, p, _ in offers]
                ranks = retrieve(
                    execute,
                    idx,
                    obs,
                    edges,
                    q,
                    vec[len(bank) + n].tolist(),
                    lambda k, idx=idx, vec=vec: vec[idx.idx[k]].tolist(),
                )
                options = {
                    "independent": independent,
                    "proposal": [p[1] for p in edges],
                    "flat": [edges[i][1] for i in ranks["flat"]],
                    "Pair": [edges[i][1] for i in ranks["joint"]],
                }
                count = min(12, *(len(v) for v in options.values()))
                row = {
                    "name": name,
                    "pairs": len(edges),
                    "guided": int(bool(ranks["joint"])),
                    "different": int(ranks["flat"] != ranks["joint"]),
                    "requested": count,
                }
                while True:
                    pageset = {
                        m: pack(bank, state, v[:count], old) for m, v in options.items()
                    }
                    if all(pageset.values()):
                        break
                    count -= 1
                    assert count >= 0
                for m, (page, size) in pageset.items():
                    assert unpack(bank, page)[0] == size <= 32000
                    retained = {tuple(r[:2]) for r in page["rows"]}
                    assert state[2] <= retained and state[5] <= {k for k, j in retained}
                    assert len(retained - state[0].keys()) == count
                    pages[name][m] = page
                    row[m + "_chars"] = size
                    row[m + "_added"] = count
                    row[m + "_removed"] = len(state[0].keys() - retained)
                row["different_pick"] = int(
                    set(options["flat"][:count]) != set(options["Pair"][:count])
                )
                for kind in ("value", "action", "participant", "revision"):
                    row[kind] = sum(
                        kind in offers[i][2] for i in ranks["joint"][:count]
                    )
                stats.append(row)
            path = out / "pack" / fn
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
