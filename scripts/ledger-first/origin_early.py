"""Exploratory availability audit before the selected role gate. No fact writes from leads."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from claim_links import valid, wanted
from claim_links_trial import run
from clauses import csv_rows
from comparable import compare, supports
from measure import save, sha
from origin_intersection import verify
from origin_routes import linked, routes
from origin_trial import Intersection, attributed


def distinct(a, b, registry):
    if not linked(a, b, "detail"):
        return False
    if a["moving"] and b["moving"]:
        return True
    common = [
        (i, x)
        for i, (x, y) in enumerate(zip(a["pattern"], b["pattern"], strict=True))
        if x == y and x != "?"
    ]
    return sum(all(tag[i] == x for i, x in common) for tag in registry.values()) == 1


class Audit(Intersection):
    def narrow(self, n, k, arm, uid, g, bank, options, desc, claims, keys):
        if arm == "both" and uid in options and len(options) > 1:
            role = wanted(g)
            other = [j for j in sorted(options) if bank[j].turn != bank[uid].turn]
            near = [j for j in other if supports(compare(desc[uid], desc[j]))]
            same = [
                j
                for j in near
                if bank[j].src["day"] == bank[uid].src["day"] != 0
                and len({bank[q].src["year"] for q in (j, uid)} - {0}) <= 1
            ]
            source = attributed(bank[uid])
            independent = [
                j
                for j in near
                if source
                and attributed(bank[j]) not in ("", source)
                and bank[j].src["wording"] != bank[uid].src["wording"]
            ]
            proposals = [
                j
                for j in near
                if role and any(c["claim"] == role for c in claims[keys[j]])
            ]
            grounded = [
                j
                for j in proposals
                if not bank[j].src["condition"]
                and any(c["claim"] == role and valid(c) for c in claims[keys[j]])
            ]
            self.leads.append(
                {
                    "name": n,
                    "side": k,
                    "role": role,
                    "other": len(other),
                    "linked": len(near),
                    "day": len(same),
                    "independent": len(independent),
                    "proposed": len(proposals),
                    "grounded": len(grounded),
                    "eligible": len(set(independent) & set(grounded) & set(same)),
                }
            )
        return super().narrow(n, k, arm, uid, g, bank, options, desc, claims, keys)


def trial(s, notes, lab, prior):
    out = lab / "output"
    a = {
        "site": "A",
        "lo": 2,
        "hi": 4,
        "pattern": "AB???",
        "moving": False,
        "colors": set(),
    }
    b = a | {"pattern": "ABC??"}
    registry = {1: "ABCDE", 2: "ABXDE", 3: "ZYXWV"}
    assert not distinct(a, b, registry) and distinct(b, b, registry)
    assert not distinct(b, b | {"pattern": "ABX??"}, registry)
    study = Audit(s, notes, out)
    study.leads = []
    run(
        s,
        notes,
        lab,
        prior / "prior/prior/prior",
        experiment=study,
        narrow=study.narrow,
    )
    routes(s, notes, out, study.tests, extra=distinct)
    verify(study.tests, study.updates)
    for f in ("decisions.csv", "predictions.csv", "intersections.csv"):
        assert sha(out / f) == sha(notes / "temporal-origin-intersection/results" / f)
    assert len(study.leads) == 17
    save(out / "leads.csv", study.leads)


def score(s, notes, lab, prior):
    out = lab / "output"
    for f in ("leads.csv", "distinct.csv"):
        assert sha(out / f) == sha(notes / "temporal-origin-intersection/early" / f)
    refs = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    for r in csv_rows(out / "distinct.csv"):
        k = refs[r["report"]]
        if k["origin"] != k["id"]:
            continue
        c = counts[r["view"], r["cut"]]
        c["n"] += 1
        c["withheld"] += not int(r["answer"])
        c[
            "correct"
            if k["entity"] == "v" + r["answer"]
            else "wrong"
            if int(r["answer"])
            else r["reason"]
        ] += 1
    save(
        out / "distinct-summary.csv",
        [
            {
                "view": v,
                "cut": t,
                **{
                    k: c[k]
                    for k in [
                        "n",
                        "correct",
                        "wrong",
                        "ambiguous",
                        "conflict",
                        "unknown",
                        "withheld",
                    ]
                },
            }
            for (v, t), c in counts.items()
        ],
    )


if __name__ == "__main__":
    {"trial": trial, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
