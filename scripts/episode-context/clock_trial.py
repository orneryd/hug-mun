"""Use the policy scores to rerank fixed evidence lists. Predict before reading keys."""

import json
import sys
from itertools import product
from pathlib import Path
from types import SimpleNamespace

from answers import choose
from clauses import csv_rows
from event_year import alternatives, consensus
from event_year_trial import walk
from identity_slots_dates import verify
from lookup import dates
from measure import save, sha
from packet import bank_for, checks, ranks
from reader import load

from episodes import classify, priority, table

MODES = ("baseline", "globalAge", "targeted")


def reorder(keys, score):
    return [
        k for i, k in sorted(enumerate(keys), key=lambda r: -score(r[1]) / (12 + r[0]))
    ]


def update_lists(row, age):
    old = {b for a, b in row["links"]}
    result = {}
    for route in ("Flat", "Joint"):
        order = ranks(row, route)
        for name, targets in [
            ("baseline", set()),
            ("globalAge", set(order)),
            ("targeted", old),
        ]:
            result[route + name] = reorder(
                order, lambda k, targets=targets: age[k] if k in targets else 1
            )[:6]
        result[route + "local"] = reorder(order[:2], age.get) + order[2:6]
        result[route + "latest"] = (
            sorted(order[:2], key=lambda k: -int(k[1:])) + order[2:6]
        )
    return result


def select(r, route, weight):
    if route == "split":
        a, b = [reorder(lane, weight) for lane in (r["lanes"][0], r["lanes"][-1])]
        return next(([x, y] for x, y in product(a, b) if x[0] != y[0]), [])
    pairs = [r["links"][i] for i in r["Pair"]]
    return next(iter(reorder(pairs, lambda pair: min(map(weight, pair)))), [])


def build(s, notes, prior, lit, out):
    verify(notes, lit, "lists-seal.csv", "literal-evidence")
    verify(notes, out, "seal.csv", "episode-context")
    graphs, _ = checks(notes)
    hashes = {r["scope"]: r["sha256"] for r in csv_rows(notes / "find-prior/seal.csv")}
    ages = table(out / "scores.csv")
    decisions = {}
    predictions = {}
    paths = {}
    for p in sorted((lit / "lists").glob("*.json")):
        file = s / "find-prior-v1/rank" / p.name
        assert sha(file) == hashes.pop(p.stem)
        bank = bank_for(s / "event-spans-v1", p.stem, graphs[p.stem])
        ix = SimpleNamespace(
            bank=bank,
            pos={k: i for i, k in enumerate(bank)},
            cues=load(prior / "base/actions" / p.name),
        )
        info = classify(ix, load(prior / "base/observations" / p.name))
        age = {
            k: ages[round(256 * (len(bank) - i - 1) / max(1, len(bank) - 1))]
            for k, i in ix.pos.items()
        }
        records = load(file)
        for name, r in load(p).items():
            predictions[name] = update_lists(
                records[int(name.rsplit("-", 1)[1]) - 1], age
            )
            if not r["day"] or len(r["choice"]["Pair"]) < 2:
                continue
            obj = decisions[name] = {}
            for route in ("split", "Pair"):
                for m in MODES:
                    pair = select(
                        r,
                        route,
                        lambda a, m=m, info=info: priority(info(tuple(a)), m, ages),
                    )
                    if m == "baseline":
                        assert pair == choose(r, route)
                    if not pair:
                        continue
                    a, b = [list(dates(bank[k][j][2])[0]) for k, j in pair]
                    assert pair[0][0] != pair[1][0]
                    v = alternatives(a, b)
                    idx = len(paths)
                    obj[route + m] = {
                        "addresses": pair,
                        "years": bool(a[0] and b[0]),
                        "index": idx if v else None,
                    }
                    if v:
                        paths[idx] = v
        info.cache_clear()
    assert not hashes and len(predictions) == 2000
    lab = out / "calendar"
    lab.mkdir()
    values = walk(prior / "reports/vehiclesRun/vehicles/native", lab, paths)
    for obj in decisions.values():
        for rec in obj.values():
            rec["days"] = consensus(values.get(rec["index"], []))
    path = out / "rankings.json"
    path.write_text(json.dumps([decisions, predictions], sort_keys=True))
    save(out / "answers-seal.csv", [{"file": path.name, "sha256": sha(path)}])


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
