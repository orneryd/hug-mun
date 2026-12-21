"""Construct candidate lists without opening the benchmark keys."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from measure import save
from refill import fill
from reply_score import tables
from span_read import inputs
from state import compact
from window_pack import matrix

from tracks import states


def suggestions(seed, priors):
    return [m[0] for k in seed if (m := priors.get(k))]


def run(s, notes, old, out):
    tracks = {
        x["scope"]: x["rows"]
        for x in map(json.loads, (out / "mentions.jsonl").read_text().splitlines())
    }
    native = {
        x["scope"]: x
        for x in map(json.loads, (out / "prior.jsonl").read_text().splitlines())
    }
    archived = tables(old, "state.jsonl")
    previous = tables(old, "results.jsonl")
    totals = Counter()
    with (out / "candidates.jsonl").open("x") as f:
        for scope, docs, _, sim in inputs(s, notes):
            ids = list(docs)
            records = tracks.pop(scope)
            test = native.pop(scope)
            assert ids == [r["id"] for r in records]
            priors = {}
            last = {}
            visits = defaultdict(list)
            for j, (r, links) in enumerate(zip(records, test["parents"], strict=True)):
                assert (links or []) == r["parents"]
                priors[ids[j]] = [ids[k] for k in links or []]
                k = tuple(r["strict"]) if r["strict"] else None
                if k:
                    visits[k].append(j)
                    totals["repeated"] += int(k in last)
                    totals["return"] += int(k in last and last[k] != j - 1)
                    last[k] = j
                totals["parents"] += len(priors[ids[j]])
            totals["streams"] += len(visits)
            totals["singletons"] += sum(len(v) == 1 for v in visits.values())
            with np.load(matrix(s, scope)) as a:
                vector = a["a"]
            keys = {
                name: [tuple(r[name]) if r[name] else None for r in records]
                for name in ("strict", "loose")
            }
            results = {}
            for name, groups in keys.items():
                cache = compact(states(vector[:-20], groups), False)
                results[name] = np.argsort(
                    -(vector[-20:] @ cache.T), kind="stable", axis=1
                )
            rows = []
            for i, (row, before, post) in enumerate(
                zip(archived.pop(scope), previous.pop(scope), test["post"], strict=True)
            ):
                totals["questions"] += 1
                for field in ("wide", "guided"):
                    totals[field + "_order_change"] += int(before[field] != post[field])
                    totals[field + "_set_change"] += int(
                        set(before[field]) != set(post[field])
                    )
                ranked = {
                    name: [ids[k] for k in positions[i]]
                    for name, positions in results.items()
                }
                ranked["raw"] = [ids[k] for k in np.argsort(-sim[i], kind="stable")]
                gate = row["Gate8Plus"]
                raw = row["Raw"]
                p = suggestions(raw, priors)
                totals["with_unread_prior"] += int(bool(set(p) - set(raw)))
                assert fill(raw, len(gate), ranked["raw"]) == row["RawPlus"]
                methods = {
                    "raw": row["RawPlus"],
                    "global": gate,
                    "prior": fill(raw, len(gate), p + gate),
                }
                for name in keys:
                    methods[name] = fill(raw, len(gate), ranked[name])
                # Larger follow-up keeps all earlier addresses of both speakers.
                dual = row["Reverse"]
                q = suggestions(dual, priors)
                m = min(len(dual) + 24, len(set(dual) | set(ids)))
                for name, order in ranked.items():
                    methods["large_" + name] = fill(dual, m, order)
                methods["large_prior"] = fill(dual, m, q + ranked["raw"])
                for name, items in methods.items():
                    big = name.startswith("large_")
                    start = dual if big else raw
                    assert items[: len(start)] == start and len(set(items)) == len(
                        items
                    ) == (m if big else len(gate))
                rows.append(methods)
            print(json.dumps({"scope": scope, "answers": rows}), file=f)
    assert not native and not previous and not tracks and not archived
    save(out / "routing.csv", [dict(totals)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
