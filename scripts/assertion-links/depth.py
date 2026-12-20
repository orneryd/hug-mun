"""Blind expansion starting at the sealed guided choices. No new path votes."""

import json
import sys
from pathlib import Path

from guided_route import time_first
from identity_slots_dates import verify
from measure import save, sha
from offer import offers, pack
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords

DEPTH = ("linked", "Pair", "up12", "up24", "up60", "protected")


def extend(s, notes, previous):
    for file in ("input-seal.csv", "seal.csv"):
        verify(notes, previous, file, "assertion-links")
    out = previous / "depth"
    (out / "pack").mkdir(parents=True)
    graphs, _ = checks(notes)
    costs = []
    files = []
    for scope, docs, questions, sims in inputs(s, notes):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        source = load(previous / "pack" / (scope + ".json"))
        links = load(previous / "links" / (scope + ".json"))
        idx = {k: i for i, k in enumerate(docs)}
        _, idf = vocab(bank)
        cases = {}
        for i, (item, sim) in enumerate(zip(questions, sims, strict=True)):
            name = f"{scope}-{i + 1}"
            q = item["question"]
            old = source[name]["linked"]
            result = {m: old for m in DEPTH}
            if time_first(q) == "opening":
                _, view = encode(bank, old)
                priority = {k: round(float(sim[idx[k]]), 6) for k in view}
                want = keywords(q)
                possible = offers(bank, links, old, want, idf, priority)
                chosen = source[name]["Pair"]
                new = {(k, j) for k, j, *_ in chosen} - {(k, j) for k, j, *_ in old}
                primary = [
                    (k, *pair[:2])
                    for k, pair in possible.items()
                    if (k, pair[1]) in new
                ]
                assert (
                    len(primary) == len(new)
                    and pack(bank, old, primary, want, idf, priority)[0] == chosen
                )
                extra = [
                    (k, *possible[k][:2])
                    for k in sorted(possible, key=lambda k: -priority[k])
                    if (k, possible[k][1]) not in new
                ]
                for m in DEPTH:
                    pairs = []
                    if m != "linked":
                        n = (
                            len(primary)
                            if m == "Pair"
                            else 60
                            if m == "protected"
                            else int(m[2:])
                        )
                        result[m], pairs = pack(
                            bank,
                            old,
                            (primary + extra)[:n],
                            want,
                            idf,
                            priority,
                            conserve=m == "protected",
                        )
                    text, after = encode(bank, result[m])
                    costs.append(
                        {
                            "name": name,
                            "method": m,
                            "chars": len(text),
                            "lost": len(view.keys() - after.keys()),
                            "applied": len(pairs),
                        }
                    )
                assert result["Pair"] == chosen
            cases[name] = result
        file = out / "pack" / (scope + ".json")
        file.write_text(json.dumps(cases, separators=(",", ":")))
        files.append(file)
        print(scope, flush=True)
    assert len(files) == 100 and len(costs) == 221 * len(DEPTH)
    save(out / "costs.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "costs.csv"]
        ],
    )


if __name__ == "__main__":
    extend(*map(Path, sys.argv[1:]))
