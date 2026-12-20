"""Reopen only complementary delivered pairs from sealed blind packets."""

import json
import sys
from pathlib import Path

from identity_slots_dates import verify
from measure import save, sha
from offer import pack
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords

from activity import candidates, protect


def positions(rows):
    return {(k, j) for k, j, _, _ in rows}


def merge(bank, obs, old, first, second, options, q, idf, priority):
    visible = positions(first)
    original = positions(old)
    other = positions(second)
    keep = protect(obs, first)
    extra = []
    for k, (a, b, *_) in options.items():
        if (k, b) in visible:
            assert (k, a) in visible
            keep.update([(k, a), (k, b)])
        elif (k, b) in other and (k, a) in visible:
            assert [k, b, 0, len(bank[k][b][2])] in second
            extra.append((k, a, b))
    assert (visible | other) - original <= {(k, v[1]) for k, v in options.items()}
    rows, added = pack(
        bank, first, extra, keywords(q), idf, priority, conserve=True, retain=keep
    )
    assert keep <= positions(rows)
    return rows, len(extra), len(added)


def run(s, notes, prior, out):
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, out, "seal.csv", "measure-paths")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    dest = out / "combo"
    folder = dest / "pack"
    folder.mkdir()
    logs = []
    files = []
    graphs, _ = checks(notes)
    for scope, docs, questions, sims in inputs(s, notes):
        path = scope + ".json"
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        before = load(out / "pack" / path)
        links = load(prior / "links" / path)
        obs = load(out / "observations" / path)
        idx = {k: i for i, k in enumerate(docs)}
        _, idf = vocab(bank)
        results = {}
        for i, (item, sim) in enumerate(zip(questions, sims, strict=True)):
            name = f"{scope}-{i + 1}"
            arms = before[name]
            q = item["question"]
            old, first, second = arms["linked"], arms["Pair"], arms["Flat"]
            row = {
                "linked": old,
                "source": arms["source"],
                "joint": first,
                "Flat": second,
                "reverse": second,
                "Pair": first,
            }
            if first != second:
                priority = {k: round(float(sim[idx[k]]), 6) for k, _, _, _ in old}
                options = candidates(bank, links, obs, old, q, idf, priority)
                for m, base, extra in (
                    ("Pair", first, second),
                    ("reverse", second, first),
                ):
                    rows, offered, used = merge(
                        bank, obs, old, base, extra, options, q, idf, priority
                    )
                    row[m] = rows
                    logs.append(
                        {
                            "name": name,
                            "method": m,
                            "offered": offered,
                            "used": used,
                            "chars": len(encode(bank, rows)[0]),
                        }
                    )
            results[name] = row
        file = folder / path
        file.write_text(json.dumps(results, separators=(",", ":")))
        files.append(file)
    assert len(files) == 100
    save(dest / "costs.csv", logs)
    save(
        dest / "seal.csv",
        [
            {"file": str(p.relative_to(dest)), "sha256": sha(p)}
            for p in files + [dest / "costs.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
