"""Recreate the precise, previously sealed four-link candidate sets."""

import json
import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph, keywords, matrix, save, sha
from linkage import features, fields
from source_text import pools
from statement import mentions, select


def read(stream, scope, k):
    name, key, data = json.loads(next(stream))
    assert (scope, k) == (name, key)
    return data


def run(s, notes, old, previous, out):
    locks = {
        r["scope"]: r["sha256"] for r in csv_rows(notes / "claim-paths/rrf/seal.csv")
    }
    assert sha(previous / "parsed.jsonl") == next(
        r["sha256"]
        for r in csv_rows(notes / "claim-paths/inputs.csv")
        if r["file"] == "parsed.jsonl"
    )
    folder = out / "rank"
    folder.mkdir()
    seals = []
    with graph(out) as db, (previous / "parsed.jsonl").open() as src:
        for scope, docs, blind, base in pools(s, notes, old):
            path = previous / "rrf/rank" / (scope + ".json")
            assert sha(path) == locks.pop(scope)
            ranks = json.loads(path.read_text())
            keys = sorted({k for r in base for k in r["pool"]})
            needed = {k for r in ranks for a, b in r["links"] for k in (a, b)}
            text = {k: docs[k][2][:2200] for k in needed}
            turns = {k: docs[k][0] for k in needed}
            parts = {}
            for k in keys:
                parsed = read(src, scope, k)
                if k in needed:
                    parts[k] = mentions(text[k], parsed)
            with np.load(matrix(s, scope)) as f:
                a = f["a"]
            vectors = {k: a[i].tolist() for i, k in enumerate(docs) if k in needed}
            rows = []
            for i, (q, b, r) in enumerate(zip(blind, base, ranks, strict=True)):
                assert (
                    r["Flat"] == b["Flat"]
                    and r["seed"] == q["ranks"]
                    and r["pool"] == b["pool"]
                )
                parsed = read(src, scope, "q" + str(i))
                terms = keywords(q["question"]) | features(fields(parsed))
                hits, sizes, spans = select(
                    db,
                    q["question"],
                    a[len(docs) + i].tolist(),
                    docs[next(reversed(docs))][0],
                    text,
                    turns,
                    vectors,
                    r["links"],
                    r["supports"],
                    parts,
                    terms,
                )
                row = {k: r[k] for k in ("pool", "seed", "links", "Flat")}
                row["adjacent"] = r["links"]
                row["Checked"] = sum(bool(p) for p in hits.values())
                row["sizes"] = sizes
                row["spans"] = spans
                row["chosen"] = hits
                for m, pair in hits.items():
                    row[m] = (
                        pair + [k for k in r["Flat"] if k not in pair] if pair else []
                    )
                rows.append(row)
            dest = folder / path.name
            dest.write_text(json.dumps(rows, separators=(",", ":")))
            seals.append({"scope": scope, "sha256": sha(dest)})
            print(scope, flush=True)
    assert len(seals) == 100 and not locks
    save(out / "seal.csv", seals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
