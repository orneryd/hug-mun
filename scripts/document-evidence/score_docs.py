"""Score sealed rankings separately from candidate generation."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load

from index_docs import load_public
from losses import detail


def references(root, notes, audit):
    c, f = load_public(root)
    refs = {}
    for i, d in enumerate(c["documents"]):
        for k, x in d["annotation_sets"][0]["annotations"].items():
            refs["contract", i, k] = (set(map(str, x["spans"])), i, x["choice"])
    for i, d in enumerate(f):
        targets = set(d["qa"]["gold_inds"])
        kind = "+".join(sorted({v.split("_")[0] for v in targets}))
        refs["finance", i, "0"] = (targets, d["id"].split("/page_")[0], kind)
    for scope, i, cat, status, r, stage, score in audit:
        assert (status == "valid") == bool(r)
        refs["beam", scope, str(i)] = (r, scope, cat)
    for d in csv_rows(notes / "temporal-agreement/routes-key.csv"):
        targets = {d["origin"]} - {d["id"]}
        refs["reports", d["id"], "0"] = (
            targets,
            0,
            "relay" if targets else "independent",
        )
    return refs


def contrast(rows, x, y):
    data = defaultdict(lambda: [0, 0])
    wins = losses = 0
    for cluster, r, out in rows:
        if not r:
            continue
        a = int(r <= set(out[x]["picks"]))
        b = int(r <= set(out[y]["picks"]))
        data[cluster][0] += b - a
        data[cluster][1] += 1
        wins += b > a
        losses += a > b
    rng = np.random.default_rng(20261220)
    v = np.array(list(data.values()))
    draws = v[rng.integers(len(v), size=(10000, len(v)))].sum(axis=1)
    lo, hi = np.quantile(100 * draws[:, 0] / draws[:, 1], [0.025, 0.975])
    return {
        "control": x,
        "trial": y,
        "clusters": len(v),
        "wins": wins,
        "losses": losses,
        "pp": round(100 * (wins - losses) / v[:, 1].sum(), 3),
        "low": round(lo, 3),
        "high": round(hi, 3),
    }


def score(refs, out):
    ranked = defaultdict(dict)
    p = out / "live/results.json"
    assert sha(p) == csv_rows(p.with_name("results-seal.csv"))[0]["sha256"]
    for d in load(p):
        k = d["corpus"], d["id"], d["q"]
        m = d["view"] + d["mode"]
        assert d["used"] <= (16000 if k[0] == "reports" else 32000)
        assert len(set(d["picks"])) == len(d["picks"]) <= 4 and m not in ranked[k]
        ranked[k][m] = d
    assert ranked.keys() == refs.keys()
    groups = defaultdict(list)
    for k, (r, cluster, kind) in refs.items():
        assert len(ranked[k]) == 4
        for label in ("all", kind):
            groups[k[0], label].append((cluster, r, ranked[k]))
    results = []
    pairs = []
    for (corpus, kind), rows in sorted(groups.items()):
        for m in ("plainFlat", "plainJoint", "contextFlat", "contextJoint"):
            valid = [(r, set(o[m]["picks"])) for _, r, o in rows if r]
            results.append(
                {
                    "corpus": corpus,
                    "kind": kind,
                    "method": m,
                    "n": len(rows),
                    "eligible": len(valid),
                    "over4": sum(len(r) > 4 for r, _ in valid),
                    "any": sum(bool(r & p) for r, p in valid),
                    "complete": sum(r <= p for r, p in valid),
                    "matches": sum(len(r & p) for r, p in valid),
                    "targets": sum(len(r) for r, p in valid),
                    "no_links": sum(not o[m]["links"] for _, _, o in rows),
                    "empty": sum(not o[m]["picks"] for _, _, o in rows),
                    "from_empty": sum(
                        not r and bool(o[m]["picks"]) for _, r, o in rows
                    ),
                    "active_context": sum(bool(o[m]["changed"]) for _, _, o in rows),
                    "changed_vs_plain_flat": sum(
                        o[m]["picks"] != o["plainFlat"]["picks"] for _, _, o in rows
                    ),
                    "max_chars": max(o[m]["used"] for _, _, o in rows),
                }
            )
        if kind == "all" and corpus != "reports":
            for a, b in [
                ("plainFlat", "plainJoint"),
                ("plainFlat", "contextFlat"),
                ("plainJoint", "contextJoint"),
                ("contextFlat", "contextJoint"),
                ("plainFlat", "contextJoint"),
            ]:
                pairs.append(dict(corpus=corpus, **contrast(rows, a, b)))
    save(out / "retrieval.csv", results)
    save(out / "paired.csv", pairs)


def overlap(s, notes, last, audit, out):
    verify(notes, last, "seal.csv", "topic-history")
    graphs, _ = checks(notes)
    metrics = defaultdict(Counter)
    prev = None
    for scope, i, cat, status, refs, stage, score in audit:
        if status != "valid":
            continue
        if scope != prev:
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            layouts = load(last / "pack" / (scope + ".json"))
            prev = scope
        for m in ("prior", "Pair"):
            rows = layouts[f"{scope}-{i + 1}"][m]["rows"]
            present = {k for k, j, a, b in rows}
            intact = {k for k, j, a, b in rows if a == 0 and b == len(bank[k][j][2])}
            for label in ("all", cat):
                v = metrics[label, stage, m]
                v.update(
                    n=1,
                    over24=int(len(refs) > 24),
                    covered=int(refs <= present),
                    one_intact_per_source=int(refs <= intact),
                    below_full=int(score < 1),
                    below_full_covered=int(score < 1 and refs <= present),
                )
    save(
        out / "overlap.csv",
        [
            dict(category=c, stage=t, layout=m, **v)
            for (c, t, m), v in sorted(metrics.items())
        ],
    )


if __name__ == "__main__":
    s, notes, root, last, out = map(Path, sys.argv[1:])
    audit = list(detail(s, notes))
    score(references(root, notes, audit), out)
    overlap(s, notes, last, audit, out)
