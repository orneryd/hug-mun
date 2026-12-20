"""Replay only the pairs actually admitted by each sealed local arm."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from offer import MODES, pack
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords

from fields import cues, propose, request


def run(s, notes, prior, local):
    verify(notes, local, "seal.csv", "missing-fields")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    out = local / "guard"
    folder = out / "pack"
    folder.mkdir()
    graphs, _ = checks(notes)
    meta = {r["name"]: r for r in csv_rows(local / "paths.csv")}
    files = []
    costs = []
    for scope, docs, questions, sims in inputs(s, notes):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        before = load(local / "pack" / (scope + ".json"))
        links = load(prior / "links" / (scope + ".json"))
        idx = {k: i for i, k in enumerate(docs)}
        _, idf = vocab(bank)
        for i, (item, sim) in enumerate(zip(questions, sims, strict=True)):
            name = f"{scope}-{i + 1}"
            q = item["question"]
            log = meta.pop(name)
            arms = before[name]
            old = arms["linked"]
            if not any(int(log[m + "_used"]) for m in MODES):
                assert all(arms[m] == old for m in MODES)
                continue
            want = keywords(q)
            priority = {k: round(float(sim[idx[k]]), 6) for k, j, x, y in old}
            candidates = propose(bank, links, old, request(q), want, idf, priority)
            assert len(candidates) == int(log["offers"])
            retain = {(k, j) for k, j, x, y in old if cues(bank[k][j][2][x:y])}
            original = {(k, j) for k, j, _, _ in old}
            for m in MODES:
                added = {(k, j) for k, j, _, _ in arms[m]} - original
                pos = {"Pair": 1, "Flat": 1, "Neighbor": 2, "Shuffle": 3}[m]
                pairs = [
                    (k, opt[0], opt[pos])
                    for k, opt in candidates.items()
                    if (k, opt[pos]) in added
                ]
                assert len(pairs) == len(added) == int(log[m + "_used"])
                assert all(
                    [k, a, 0, len(bank[k][a][2])] in arms[m] for k, a, _ in pairs
                )
                # Only actually delivered pairs are known, so check an unrestricted
                # repack for the effect of removing failed proposals' protection.
                plain, _ = pack(bank, old, pairs, want, idf, priority, conserve=True)
                match = plain == arms[m]
                guarded, used = pack(
                    bank, old, pairs, want, idf, priority, conserve=True, retain=retain
                )
                assert retain <= {(k, j) for k, j, _, _ in guarded}
                costs.append(
                    {
                        "name": name,
                        "method": m,
                        "matched_control": int(match),
                        "input": len(pairs),
                        "accepted": len(used),
                        "chars": len(encode(bank, guarded)[0]),
                    }
                )
                arms[m] = guarded
        file = folder / (scope + ".json")
        file.write_text(json.dumps(before, separators=(",", ":")))
        files.append(file)
    assert len(files) == 100 and not meta
    save(out / "costs.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "costs.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
