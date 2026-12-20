"""Post hoc logical filtering of sealed leads. Never write an identity from a rank."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from witness import conflicts, domains, inputs, mask


def possibilities(paths, ids):
    allowed = defaultdict(set)
    links = defaultdict(set)
    n = 0
    for x in paths:
        n += 1
        for i in x:
            allowed[ids[i]].add(x[i][0])
        for a, b in combinations(x, 2):
            links[frozenset((ids[a], ids[b]))].add(x[a][0] == x[b][0])
    return n, allowed, links


def reorder(subject, rank, links):
    must = []
    uncertain = []
    for k in rank:
        relation = links.get(frozenset((subject, k)), set())
        if relation == {True}:
            must.append(k)
        elif True in relation:
            uncertain.append(k)
    return must, must + uncertain


def generate(s, notes, out):
    verify(notes, out, "vehicle-seal.csv", "report-bridge")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    ids = {i: r["id"] for i, r in items.items()}
    times = {r["id"]: r["received"] for r in items.values()}
    bad = conflicts(items, roads, out / "vehicles/native", out)
    base = [a for a in spec["anchors"] if a[-1] <= min(times.values())]
    data = csv_rows(out / "leads.csv")
    result = []
    for policy, anchors in (("initial", base), ("late", spec["anchors"])):
        for cap in (0, 1):
            cache = {}
            for row in data:
                who = row["subject"]
                stage = row["stage"]
                cut = (
                    times[who]
                    if stage == "arrival"
                    else max(x[-1] for x in spec["anchors"])
                )
                if cut not in cache:
                    pool = domains(items, anchors, roads, cut)
                    cache[cut] = possibilities(worlds(pool, bad, cap), ids)
                n, allowed, links = cache[cut]
                ranked = row["leads"].split()
                assert all(times[k] <= cut for k in ranked)
                strict, mixed = reorder(who, ranked, links)
                assert set(strict) <= set(mixed) <= set(ranked)
                result.append(
                    {
                        "policy": policy,
                        "errors": cap,
                        "stage": stage,
                        "cut": cut,
                        "subject": who,
                        "method": row["method"],
                        "worlds": n,
                        "possible": " ".join(sorted(allowed[who])),
                        "strict": " ".join(strict),
                        "mixed": " ".join(mixed),
                    }
                )
    assert len(result) == 432
    save(out / "choices.csv", result)
    save(
        out / "choices-seal.csv",
        [{"file": "choices.csv", "sha256": sha(out / "choices.csv")}],
    )


def audit(notes, out):
    verify(notes, out, "choices-seal.csv", "report-bridge")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    data = csv_rows(out / "choices.csv")
    results = []
    for policy in ("initial", "late"):
        for cap in ("0", "1"):
            for stage in ("arrival", "final"):
                for method in ("single", "Pair", "flat"):
                    part = [
                        r
                        for r in data
                        if (r["policy"], r["errors"], r["stage"], r["method"])
                        == (policy, cap, stage, method)
                    ]
                    assert len(part) == 18
                    for ranking in ("strict", "mixed"):
                        correct = wrong = hits = none = assigned = wrong_id = (
                            multiple
                        ) = conflict = wrong_link = leads = 0
                        for r in part:
                            v = truth[r["subject"]]
                            ranked = r[ranking].split()
                            same = [truth[k] == v for k in ranked]
                            leads += len(same)
                            wrong_link += same.count(False)
                            correct += bool(same and same[0])
                            wrong += bool(same and not same[0])
                            hits += any(same[:3])
                            none += not same
                            possible = r["possible"].split()
                            assigned += possible == [v]
                            wrong_id += len(possible) == 1 and possible != [v]
                            multiple += len(possible) > 1
                            conflict += not possible
                        results.append(
                            {
                                "policy": policy,
                                "errors": cap,
                                "stage": stage,
                                "method": method,
                                "rule": ranking,
                                "correct_first": correct,
                                "wrong_first": wrong,
                                "withheld": none,
                                "three": hits,
                                "links": leads,
                                "wrong_links": wrong_link,
                                "correct_id": assigned,
                                "wrong_id": wrong_id,
                                "ambiguous": multiple,
                                "conflicts": conflict,
                            }
                        )
    save(out / "histories.csv", results)


if __name__ == "__main__":
    {"generate": generate, "audit": audit}[sys.argv[1]](*map(Path, sys.argv[2:]))
