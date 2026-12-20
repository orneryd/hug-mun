"""Reconcile repeated event mentions without treating them as independent sources."""

import sys
from itertools import combinations
from pathlib import Path

from claim_links import valid, wanted
from claim_links_trial import run
from clarification import anchored, apply, controls, verify, verify_groups
from clarification_routes import delayed
from clauses import csv_rows
from comparable import compare, supports
from measure import save, sha
from origin_early import distinct
from origin_intersection import verify as verify_origins
from origin_routes import routes
from origin_trial import ARMS, Intersection, attributed
from precision_trial import Experiment


def grouped(pairs, arm):
    if not pairs or arm == "prior":
        return False
    return all(
        p["day_match"]
        and p["grounded"]
        and (arm == "turn" or p["same"])
        and (arm != "both" or p["anchor"])
        for p in pairs
    )


def inspect_pair(i, j, bank, desc, grounded, names, predecessors, tests):
    a, b = bank[i], bank[j]
    assert a.turn < b.turn
    owner, author = [names.setdefault(attributed(w), len(names)) for w in (a, b)]
    old, new = a.src, b.src
    same = bool(owner and owner == author)
    role = grounded(i) and grounded(j)
    day = bool(old["day"] and new["day"] == old["day"])
    agree = day and len({old["year"], new["year"]} - {0}) <= 1
    anchor = anchored(desc[i], desc[j], b.words, predecessors)
    patch = {
        "owner": owner,
        "author": author,
        "key": i,
        "target": i if anchor else 0,
        "version": 1,
        "parent": 1,
        "prior": a.turn,
        "received": b.turn,
        "cutoff": b.turn,
        "direct": role and day,
        "unique": anchor,
        "correction": False,
        "old": old["year"],
        "detail": new["year"],
    }
    tests.append(patch)
    status, _, _ = apply(patch)
    return {
        "earlier": i,
        "later": j,
        "same": int(same),
        "day_match": int(agree),
        "different_day": int(bool(old["day"] and new["day"] and not day)),
        "year_conflict": int(day and not agree),
        "year_offer": int(day and not old["year"] and bool(new["year"])),
        "repeated_wording": int(
            bool(old["wording"] and old["wording"] == new["wording"])
        ),
        "grounded": int(role),
        "anchor": int(anchor),
        "status": status,
    }


class Study(Intersection):
    def __init__(self, s, notes, out):
        super().__init__(s, notes, out)
        self.patches = []
        self.pairs = []
        self.counts = []
        self.groups = {}

    def reports(self, s, notes, raw, out):
        checks = Experiment.reports(self, s, notes, raw, out)
        save(out / "controls-update.csv", controls(self.patches))
        routes(s, notes, out, self.tests, extra=distinct)
        delayed(s, notes, out, self.patches)
        return checks

    def narrow(self, n, k, arm, uid, g, bank, options, desc, claims, keys):
        if arm == "prior":
            self.groups[n, k] = []
            if uid:
                self.inspect(n, k, uid, wanted(g), bank, options, desc, claims, keys)
        ambiguous = uid in options and len(options) > 1
        merged = (
            ambiguous
            and len(self.groups[n, k]) == len(options) * (len(options) - 1) // 2
            and grouped(self.groups[n, k], arm)
        )
        self.counts.append(
            {
                "name": n,
                "side": k,
                "arm": arm,
                "ambiguous": int(ambiguous),
                "merged": int(merged),
            }
        )
        return g["unique"] or merged

    def inspect(self, n, k, uid, role, bank, options, desc, claims, keys):
        def related(x, y):
            return supports(compare(desc[x], desc[y]))

        def grounded(x):
            return bool(
                role
                and not bank[x].src["condition"]
                and sum(c["claim"] == role and valid(c) for c in claims[keys[x]]) == 1
            )

        pool = sorted(bank, key=lambda x: (bank[x].turn, x))
        for i, j in combinations(pool, 2):
            compete = uid in options and {i, j} <= options
            if uid not in (i, j) and not compete:
                continue
            if bank[i].turn == bank[j].turn or not related(i, j):
                continue
            size = sum(bank[x].turn < bank[j].turn and related(x, j) for x in pool)
            row = inspect_pair(
                i, j, bank, desc, grounded, self.names, size, self.patches
            )
            self.pairs.append(
                dict(name=n, side=k, selected=uid, compete=int(compete), **row)
            )
            if compete:
                self.groups[n, k].append(row)


def trial(s, notes, lab, prior):
    out = lab / "output"
    study = Study(s, notes, out)
    run(
        s,
        notes,
        lab,
        prior / "prior/prior/prior/prior",
        experiment=study,
        narrow=study.narrow,
    )
    verify(study.patches)
    verify_origins(study.tests, [])
    assert (
        len(study.counts) == 1600
        and sum(r["ambiguous"] for r in study.counts) == 4 * 17
    )
    save(out / "proposals.csv", study.pairs)
    save(out / "groups.csv", study.counts)
    prev = notes / "temporal-origin-intersection"
    verify_groups(
        csv_rows(out / "groups.csv"),
        csv_rows(out / "proposals.csv"),
        csv_rows(prev / "results/origins.csv"),
        ARMS,
    )
    assert sha(out / "distinct.csv") == sha(prev / "early/distinct.csv")
    for f in ("decisions.csv", "predictions.csv"):
        assert [r for r in csv_rows(out / f) if r["arm"] == "prior"] == [
            r for r in csv_rows(prev / "results" / f) if r["arm"] == "prior"
        ]
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "proposals.csv",
                "groups.csv",
                "delayed.csv",
                "controls-update.csv",
                "distinct.csv",
                "routes.csv",
            )
        ],
    )


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:]))
