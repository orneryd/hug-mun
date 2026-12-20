"""Ground positive historical answer lines on the same, independently sealed sources."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save
from role_match_score import records
from timeline_axes import keywords


def score(s, notes, out):
    folder = out / "ground"
    verify(notes, folder, "seal.csv", "event-equivalence/ground")
    route = {r["name"]: int(r["routed"]) for r in csv_rows(folder / "routing.csv")}
    selections = csv_rows(folder / "picks.csv")
    picks = {(r["name"], int(r["i"]), r["arm"], r["method"]): r for r in selections}
    assert len(picks) == len(selections)
    positive = defaultdict(dict)
    for r in csv_rows(out / "matched.csv"):
        positive[r["name"]][int(r["i"])] = int(r["j"])
    assert sum(map(len, positive.values())) == 198
    methods = ("lexical", "support", "guarded", "mutual")
    totals = defaultdict(Counter)
    per_q = defaultdict(dict)
    ordering = set()
    for name, _, width, _, _, bank, _, groups, refs in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        ordering.add(name)
        for arm in ("prior", "direct"):
            for method in methods:
                c = totals[arm, method]
                c.update(
                    questions=1,
                    routed=route[name],
                    positive=len(positive[name]),
                    targets=len(refs),
                )
                hits = 0
                for i, j in positive[name].items():
                    pick = picks.get((name, i, arm, method))
                    if not pick:
                        continue
                    turn = pick["k"]
                    line = bank[turn][int(pick["j"])][2]
                    ok = measure(groups, [refs[j]], {turn: [keywords(line)]}, True)[1]
                    hits += ok
                    c.update(
                        selected=1,
                        fallback=int(pick["fallback"]),
                        changed=int(int(pick["rank"]) > 0),
                    )
                c.update(hits=hits)
                per_q[arm, method][name] = hits
    assert len(ordering) == 200 and len(route) == 2000 and positive.keys() <= ordering
    summary = []
    for (arm, method), values in totals.items():
        step = paired(
            {
                name: (per_q[arm, "lexical"][name], v)
                for name, v in per_q[arm, method].items()
            }
        )
        summary.append({"arm": arm, "method": method, **values, **step})
    save(out / "support.csv", summary)
    print("routed", sum(route.values()), "ordering", sum(route[n] for n in ordering))
    full = []
    for arm, method in totals:
        part = [r for r in selections if r["arm"] == arm and r["method"] == method]
        full.append(
            {
                "arm": arm,
                "method": method,
                "lines": len(part),
                "questions": len({r["name"] for r in part}),
                "fallback": sum(int(r["fallback"]) for r in part),
                "changed": sum(int(r["rank"]) != 0 for r in part),
            }
        )
    save(out / "routing.csv", full)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
