"""Blind replay anchored on the preceding linked packet."""

import json
import sys
from pathlib import Path

import numpy as np
from discover import graph, save, sha
from guided_route import time_first
from identity_slots_dates import verify
from offer import MODES, offers, pack, select
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

ARMS = ("linked", "both_pages", *MODES, "Conserve")


def run(s, notes, previous, out):
    verify(notes, out, "input-seal.csv", "assertion-links")
    verify(notes, previous, "seal.csv", "event-budget")
    graphs, _ = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    files = []
    counts = []
    costs = []
    with graph(out) as execute:
        for scope, docs, questions, sims in inputs(s, notes):
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            before = load(previous / "pack" / (scope + ".json"))
            links = load(out / "links" / (scope + ".json"))
            assert list(bank) == list(docs) == list(links)
            idx = {k: i for i, k in enumerate(docs)}
            with np.load(matrix(s, scope)) as data:
                a = data["a"]
            _, idf = vocab(bank)
            cases = {}
            for i, (item, sim) in enumerate(zip(questions, sims, strict=True)):
                name = f"{scope}-{i + 1}"
                q = item["question"]
                old = before[name]["linked"]
                _body, view = encode(bank, old)
                methods = {m: old for m in ARMS}
                methods["both_pages"] = before[name]["both_pages"]
                if time_first(q) == "opening":
                    want = keywords(q)
                    priority = {k: round(float(sim[idx[k]]), 6) for k in view}
                    possible = offers(bank, links, old, want, idf, priority)
                    chosen, stats = select(
                        execute,
                        bank,
                        possible,
                        q,
                        a[len(docs) + i].tolist(),
                        lambda k, a=a, idx=idx: a[idx[k]].tolist(),
                    )
                    entry = {
                        "name": name,
                        "candidates": len(possible),
                        **{
                            key: stats[key]
                            for key in (
                                "groups",
                                "different_neighbor",
                                "different_shuffle",
                                *MODES,
                            )
                        },
                    }
                    for m in ARMS:
                        applied = []
                        if m not in ARMS[:2]:
                            pairs = chosen["Pair" if m == "Conserve" else m]
                            methods[m], applied = pack(
                                bank,
                                old,
                                pairs,
                                want,
                                idf,
                                priority,
                                conserve=m == "Conserve",
                            )
                        material, after = encode(bank, methods[m])
                        costs.append(
                            {
                                "name": name,
                                "method": m,
                                "chars": len(material),
                                "reports": len(after),
                                "added": len(after.keys() - view.keys()),
                                "lost": len(view.keys() - after.keys()),
                                "applied": len(applied),
                            }
                        )
                    counts.append(entry)
                cases[name] = methods
            file = folder / (scope + ".json")
            file.write_text(json.dumps(cases, separators=(",", ":")))
            files.append(file)
            print(scope, flush=True)
    assert len(files) == 100 and len(counts) == 221
    save(out / "paths.csv", counts)
    save(out / "costs.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv", out / "costs.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
