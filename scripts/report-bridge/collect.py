"""Run both shortlists on the same NornicDB build before measuring any labels."""

import json
import sys
from pathlib import Path

import numpy as np
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from span_read import inputs
from window_pack import matrix

from bridge import Index, retrieve


def run(s, notes, prior, out):
    for path, table, study in [
        (prior, "seal.csv", "action-index"),
        (out, "index.csv", "action-index"),
        (out, "inventory.csv", "measure-paths"),
    ]:
        verify(notes, path, table, study)
    graphs, _ = checks(notes)
    dest = out / "paths"
    dest.mkdir()
    stats = []
    hashes = []
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            name = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            assert list(bank) == list(docs)
            idx = Index(bank, load(out / "actions" / name))
            obs = load(out / "observations" / name)
            baseline = load(prior / "pack" / name)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            result = {}
            for i, (question, sim) in enumerate(zip(qs, sims, strict=True)):
                key = f"{scope}-{i + 1}"
                q = question["question"]
                before = baseline[key]["append"]["rows"]
                simple, many, n = idx.select(
                    q, before, {k: round(float(sim[j]), 6) for j, k in enumerate(docs)}
                )
                item = {}
                row = {
                    "name": key,
                    "channels": n,
                    "unseen": len(bank) - len({r[0] for r in before}),
                    "different": int(simple != many),
                }
                for method, pairs in (("single", simple), ("multi", many)):
                    if method == "multi" and simple == many:
                        rec = item["single"]
                    else:
                        rec = retrieve(
                            execute,
                            idx,
                            obs,
                            pairs,
                            q,
                            vec[len(docs) + i].tolist(),
                            lambda k, idx=idx, vec=vec: vec[idx.idx[k]].tolist(),
                        )
                        rec["pairs"] = pairs
                    item[method] = rec
                    row.update(
                        {
                            method + "_" + k: v
                            for k, v in {
                                "offered": len(pairs),
                                "guided": int(bool(rec["joint"])),
                                "flat": int(bool(rec["flat"])),
                                "one": rec["one"],
                                "both": rec["both"],
                                "changed": int(
                                    bool(
                                        rec["joint"]
                                        and rec["joint"][0] != rec["flat"][0]
                                    )
                                ),
                            }.items()
                        }
                    )
                stats.append(row)
                result[key] = item
            p = dest / name
            p.write_text(json.dumps(result, separators=(",", ":")))
            hashes.append({"file": str(p.relative_to(out)), "sha256": sha(p)})
            print(scope, flush=True)
    assert len(hashes) == 100 and len(stats) == 2000
    save(out / "runs.csv", stats)
    save(
        out / "winners.csv",
        hashes + [{"file": "runs.csv", "sha256": sha(out / "runs.csv")}],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
