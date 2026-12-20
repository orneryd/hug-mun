"""Spend leftover line-addressed capacity on whole disjoint paths only."""

import json
import sys
from pathlib import Path

from activity import annotate, candidates
from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs

from reading import repack


def reachable(execute, bank, obs, options):
    if not options:
        return []
    pairs = [[k, a, b] for k, (a, b, *_) in options.items()]
    coords = sorted(
        ((k, j) for k, a, b in pairs for j in (a, b)),
        key=lambda t: (int(t[0][1:]), t[1]),
    )
    ids = {p: f"a{i}" for i, p in enumerate(coords, 1)}
    links = [[ids[k, max(a, b)], ids[k, min(a, b)]] for k, a, b in pairs]
    # Only order and claim membership are read here. One constant coordinate
    # satisfies the probe's storage shape. No vector index or ranking is run.
    result = execute(
        {
            "Cut": len(coords),
            "LinksOnly": True,
            "Vector": [1],
            "Reports": [
                {"ID": ids[k, j], "Turn": i, "Text": bank[k][j][2], "Vector": [1]}
                for i, (k, j) in enumerate(coords, 1)
            ],
            "Evidence": {
                ids[k, j]: data
                for k, j in coords
                if (data := annotate(bank, obs, k, j))
            },
            "Links": links,
        }
    )
    assert result["Checked"] == 0 and not result["Flat"]
    live = result.get("Live", [])
    assert all(edge in links for edge in live)
    return [p for p, link in zip(pairs, links, strict=True) if link in live]


def available(bank, rows, live):
    present = {(k, j): y - x for k, j, x, y in rows}
    choices = []
    for k, a, b in live:
        if (k, a) not in present or (k, b) in present:
            continue
        choices.append([k, a, b])

    def length(p):
        k, a, b = p
        return len(bank[k][a][2]) - present[k, a] + len(bank[k][b][2])

    return {
        "Pair": choices,
        "reverse": choices[::-1],
        "shortest": sorted(choices, key=length),
    }


def vehicles(s, notes, prior, root, graphs, execute):
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    links = load(prior / "links/fiction.json")
    obs = load(root / "observations/fiction.json")
    source = {
        "u" + str(i): r
        for i, r in enumerate(csv_rows(notes / "temporal-agreement/reports.csv"), 1)
    }
    cases = csv_rows(root / "vehicles/police.csv")
    keys = {r["subject_report"] for r in cases}
    proposals = []
    for c in cases:
        visible = [
            j
            for j, r in source.items()
            if r["id"] in keys
            and (
                c["stage"] == "final"
                or int(r["received"])
                <= int(
                    next(
                        x["received"]
                        for x in source.values()
                        if x["id"] == c["subject_report"]
                    )
                )
            )
        ]
        assert len(visible) == int(c["retained"])
        k = next(j for j in visible if source[j]["id"] == c["subject_report"])
        first = [[j, 0, 0, len(bank[j][0][2])] for j in visible]
        q = "Which plate characters were reported? " + bank[k][0][2]
        choices = candidates(
            bank, links, obs, first, q, {}, dict.fromkeys(visible, 0), identifier=True
        )
        live = reachable(execute, bank, obs, choices)
        _, stats = repack(bank, obs, first, live, q, "lines", 16000)
        assert len(live) == stats["used"]
        proposals.append(
            {
                "stage": c["stage"],
                "report": c["subject_report"],
                "paths": len(live),
                "chars": stats["chars"],
                "destination": next((b for j, _, b in live if j == k), -1),
            }
        )
    assert len(proposals) == 36
    save(root / "extra/vehicles.csv", proposals)


def run(s, notes, prior, root):
    verify(notes, root / "space", "seal.csv", "source-space")
    verify(notes, root, "inventory.csv", "measure-paths")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    graphs, _ = checks(notes)
    winners = load(root / "winners.json")
    logs = {r["name"]: r for r in csv_rows(root / "paths.csv")}
    out = root / "extra"
    paths = []
    costs = []
    (out / "pack").mkdir()
    with graph(out / "graph") as execute:
        vehicles(s, notes, prior, root, graphs, execute)
        for scope, docs, questions, sims in inputs(s, notes):
            path = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            obs = load(root / "observations" / path)
            links = load(prior / "links" / path)
            cases = load(root / "space/pack" / path)
            _, idf = vocab(bank)
            idx = {k: i for i, k in enumerate(docs)}
            result = {}
            for i, (question, sim) in enumerate(zip(questions, sims, strict=True)):
                name = f"{scope}-{i + 1}"
                q = question["question"]
                page = cases[name]
                old = page["linked"]
                _, view = encode(bank, old)
                priority = {k: round(float(sim[idx[k]]), 6) for k in view}
                opts = candidates(bank, links, obs, old, q, idf, priority)
                live = reachable(execute, bank, obs, opts)
                assert len(opts) == int(logs[name]["offers"])
                assert all(p in live for group in winners[name].values() for p in group)
                row = {
                    "name": name,
                    "offers": len(opts),
                    "explicit": logs[name]["explicit"],
                    "live": len(live),
                }
                methods = {"linked": old, "source": page["both"]}
                rows = page["both"]["rows"]
                for m, choices in available(bank, rows, live).items():
                    methods[m], stats = repack(bank, obs, rows, choices, q, "lines")
                    row.update({m + "_" + k: v for k, v in stats.items()})
                costs.append(row)
                result[name] = methods
            dest = out / "pack" / path
            dest.write_text(json.dumps(result, separators=(",", ":")))
            paths.append(dest)
            print(scope, flush=True)
    assert len(costs) == 2000 and len(paths) == 100
    save(out / "paths.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in paths + [out / "paths.csv", out / "vehicles.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
