"""Label-aware diagnostic ceilings only. Never used to select evidence."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment_citations import measure
from measure import save
from prewrite import encode
from reader import load
from role_match_score import records
from timeline_axes import keywords


def expand(links, seen):
    adjacency = defaultdict(set)
    for a, b, *_ in links:
        adjacency[a].add(b)
        adjacency[b].add(a)
    direct = seen.union(*(adjacency[j] for j in seen))
    component = direct.copy()
    work = list(direct - seen)
    while work:
        j = work.pop()
        for i in adjacency[j] - component:
            work.append(i)
            component.add(i)
    return direct, component


def audit(s, notes, out):
    for filename in ("input-seal.csv", "seal.csv"):
        verify(notes, out, filename, "assertion-links")
    old = {
        (r["name"], r["method"]): int(r["strict"]) for r in csv_rows(out / "items.csv")
    }
    totals = Counter()
    rows = []
    previous = None
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != previous:
            previous = scope
            pages = load(out / "pack" / (scope + ".json"))
            links = load(out / "links" / (scope + ".json"))
        methods = pages[name]
        keys = {k for g in groups for opt in g for k in opt}
        direct = {}
        component = {}
        whole = {}
        completed = {}
        starts = defaultdict(set)
        for k, j, *_ in methods["linked"]:
            starts[k].add(j)
        for k in keys & starts.keys():
            words = [keywords(x[2]) for x in bank[k]]
            adjacent, all_links = expand(links[k], starts[k])
            completed[k] = [words[j] for j in starts[k]]
            direct[k] = [words[j] for j in adjacent]
            component[k] = [words[j] for j in all_links]
            whole[k] = words

        def terms(m, bank=bank, methods=methods, keys=keys):
            _, v = encode(bank, methods[m])
            return {k: [keywords(x[2]) for x in v[k]] for k in keys & v.keys()}

        control, pair = terms("linked"), terms("Pair")
        union = {k: control[k] + pair.get(k, []) for k in control}
        assert pair.keys() <= control.keys()
        row = {"events": len(ref)}
        for label, reading in [
            ("linked", control),
            ("Pair", pair),
            ("both", union),
            ("completed", completed),
            ("direct", direct),
            ("component", component),
            ("whole", whole),
        ]:
            row[label] = measure(groups, ref, reading, True)[1]
        assert all(row[k] == old[name, k] for k in ("linked", "Pair"))
        assert (
            max(row["linked"], row["Pair"])
            <= row["both"]
            <= row["direct"]
            <= row["component"]
            <= row["whole"]
        )
        assert row["linked"] <= row["completed"] <= row["direct"]
        totals.update(row)
        rows.append({"name": name, **row})
    assert len(rows) == 200
    save(out / "gaps.csv", rows)
    save(out / "limits.csv", [dict(totals)])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
