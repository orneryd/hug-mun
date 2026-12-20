"""Blind lazy predecessor graph. Only the scorer loads the reference data."""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ledger-first"))
import itertools

from measure import save, sha
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix


@contextmanager
def graph(out):
    with (
        (out / "graph.log").open("a") as log,
        subprocess.Popen(
            [out / "probe"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            env={
                **os.environ,
                "NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED": "true",
            },
            text=True,
        ) as p,
    ):

        def run(req):
            print(
                json.dumps(req, separators=(",", ":"), allow_nan=False),
                file=p.stdin,
                flush=True,
            )
            for line in p.stdout:
                if line.startswith("{"):
                    result = json.loads(line)
                    assert result["Checked"] == sum(
                        bool(result[k]) for k in ("Joint", "Destination", "Recent")
                    )
                    return result
                log.write(line)
            raise RuntimeError("probe stopped, inspect graph.log")

        yield run
        p.stdin.close()
        assert p.wait() == 0


def neighbors(i, similarity, words, later=False):
    source = words(i)
    scores = []
    side = similarity[i + 1 :] if later else similarity[:i]
    for raw in np.argsort(-side, kind="stable")[:32]:
        j = int(raw) + (i + 1 if later else 0)
        common = source & words(j)
        if any(w.isalpha() for w in common):
            dice = 2 * len(common) / (len(source) + len(words(j)))
            scores.append((float(similarity[j]) + dice, int(j)))
    return [j for _, j in sorted(scores, reverse=True)[:2]]


def recent(keys, seeds, turn):
    order = sorted(keys, key=turn)
    return [
        [b, a] for a, b in itertools.pairwise(order) if b in seeds and turn(a) < turn(b)
    ]


def prepare(docs, blind, a, dual=False):
    keys = list(docs)
    index = {k: i for i, k in enumerate(keys)}
    cache = {}

    def words(j):
        if j not in cache:
            cache[j] = keywords(docs[keys[j]][2])
        return cache[j]

    starts = sorted({index[k] for q in blind for k in q["ranks"]})
    prior = {}
    for offset in range(0, len(starts), 64):
        group = starts[offset : offset + 64]
        sim = a[group] @ a[: len(keys)].T
        for i, s in zip(group, sim, strict=True):
            hits = neighbors(i, s, words)
            if dual:
                hits = hits[:1] + neighbors(i, s, words, later=True)[:1]
            prior[keys[i]] = [keys[j] for j in hits]
    for q, vec in zip(blind, a[len(keys) :], strict=True):
        seeds = q["ranks"]
        assert len(set(seeds)) == len(seeds) <= 24
        links = [[k, b] for k in seeds for b in prior[k]]
        pool = list(dict.fromkeys(seeds + [b for _, b in links]))
        links = [
            list(pair)
            for pair in dict.fromkeys(
                (k, b) if index[k] > index[b] else (b, k) for k, b in links
            )
        ]
        reports = [
            {
                "ID": k,
                "Text": docs[k][2][:2200],
                "Turn": docs[k][0],
                "Vector": a[index[k]].tolist(),
            }
            for k in pool
        ]
        yield {
            "Query": q["question"],
            "Vector": vec.tolist(),
            "Reports": reports,
            "Links": links,
            "Adjacent": recent(pool, seeds, lambda k: docs[k][0]),
            "Cut": docs[keys[-1]][0],
        }


def run(s, notes, out, dual=False):
    folder = out / "rank"
    folder.mkdir()
    files = []
    with graph(out.parent if dual else out) as execute:
        for scope, docs, blind, _ in inputs(s, notes):
            with np.load(matrix(s, scope)) as f:
                a = f["a"]
            ranks = []
            for q, item in zip(blind, prepare(docs, blind, a, dual), strict=True):
                pred = execute(item)
                pool = [r["ID"] for r in item["Reports"]]
                assert set(pred["Flat"]) <= set(pool)
                ranks.append(
                    dict(
                        seed=q["ranks"],
                        links=item["Links"],
                        pool=pool,
                        adjacent=item["Adjacent"],
                        **pred,
                    )
                )
            dest = folder / (scope + ".json")
            dest.write_text(json.dumps(ranks, separators=(",", ":")))
            files.append({"scope": scope, "sha256": sha(dest)})
            print(scope, flush=True)
    assert len(files) == 100
    save(out / "seal.csv", files)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), dual=sys.argv[4:] == ["dual"])
