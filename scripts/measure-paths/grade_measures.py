"""Only after sealing, intersect complete source intervals with rubric values."""

import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from inventory_score import measure_packets
from measure import save, sha
from prewrite_score import unpack
from reader import load
from role_match_score import rotated_references
from score_fields import Numbers, summarize
from sequence_score import chronology

from activity import ARMS, family
from measured_spans import tokenize, topics


def tokens(lines):
    return {(u, v) for line in lines for _, _, u, v, _ in tokenize(line)}


def occurrences(bank, obs, refs):
    for k in sorted(refs):
        for row, items in zip(bank[k], obs[k], strict=True):
            for a, b, unit, value, activity in items:
                yield (unit, value), k, row[0] + a, row[0] + b, activity, bool(row[4])


def observed(records, view, q):
    seen = set()
    near = set()
    unqualified = set()
    for key, k, a, b, activity, qualified in records:
        if any(x <= a and b <= y for x, y, _ in view.get(k, ())):
            seen.add(key)
            if not qualified:
                unqualified.add(key)
            if q.intersection(activity):
                near.add(key)
    return seen, near, unqualified


class Bound(Numbers):
    def __init__(self, s, base, packets, out):
        super().__init__(s, base, packets)
        self.out = out
        self.typed = []
        self.bytype = defaultdict(Counter)
        self.changed = []
        self.audit = {}
        self.inventory = None

    def observe(self, row, cat, status, refs, ref, bank, material):
        super().observe(row, cat, status, refs, ref, bank, material)
        if status != "valid":
            return
        name = row["name"]
        scope, idx = name.rsplit("-", 1)
        if self.inventory != scope:
            self.inventory = scope
            self.obs = load(self.out / "observations" / (scope + ".json"))
        q = self.blind[int(idx) - 1]["question"]
        (alt,) = [r["rubric"] for r in self.edits[cat] if r["question"] == q]
        records = list(occurrences(bank, self.obs, refs))
        possible = {k for k, *_ in records} - tokens([q])
        seen, near, unqualified = observed(records, material, topics(q))
        m = row["method"]
        for version, rubric in (("original", ref), ("corrected", alt)):
            target = tokens(rubric) & possible
            if not target:
                continue
            present = seen & target
            if m == "source":
                self.audit[name, version] = present
            if m == "Pair":
                before = self.audit[name, version]
                self.changed.append(
                    {
                        "name": name,
                        "version": version,
                        "category": cat,
                        "gained": len(present - before),
                        "lost": len(before - present),
                    }
                )
            self.typed.append(
                {
                    "name": name,
                    "category": cat,
                    "method": m,
                    "version": version,
                    "targets": len(target),
                    "found": len(present),
                    "near": len(near & target),
                    "clear": len(unqualified & target),
                }
            )
            for key in target:
                kind = family(key[0])
                kind = "count" if kind.startswith("count-") else kind
                c = self.bytype[version, m, kind]
                c["all"] += 1
                c["found"] += int(key in seen)
                c["near"] += int(key in near)


def totals(out, content, arms):
    value_totals(out, content, arms)
    usage(out)


def value_totals(out, content, arms):
    save(out / "bound-detail.csv", content.typed)
    save(out / "changed.csv", content.changed)
    save(
        out / "types.csv",
        [
            {"version": v, "method": m, "family": f, **dict(counts)}
            for (v, m, f), counts in sorted(content.bytype.items())
        ],
    )
    results = []
    contrasts = []
    for version in ("original", "corrected"):
        scores = {}
        for m in arms:
            subset = [
                r for r in content.typed if r["method"] == m and r["version"] == version
            ]
            scores[m] = {r["name"]: int(r["targets"] == r["found"]) for r in subset}
            assert len(scores[m]) == len(subset)
            results.append(
                {
                    "version": version,
                    "method": m,
                    "eligible": len(subset),
                    "complete": sum(scores[m].values()),
                    "fraction": mean(scores[m].values()),
                    **{
                        key: sum(r[key] for r in subset)
                        for key in ("targets", "found", "near", "clear")
                    },
                }
            )
        for m in arms[:-1]:
            assert scores[m].keys() == scores["Pair"].keys()
            contrasts.append(
                {
                    "version": version,
                    "before": m,
                    **paired(
                        {
                            name: (score, scores["Pair"][name])
                            for name, score in scores[m].items()
                        }
                    ),
                }
            )
    save(out / "bound.csv", results)
    save(out / "contrasts.csv", contrasts)


def usage(out):
    if out.name == "combo":
        costs = list(csv_rows(out / "costs.csv"))
        save(
            out / "usage.csv",
            [
                {
                    "method": m,
                    "offered": sum(
                        int(r["offered"]) for r in costs if r["method"] == m
                    ),
                    "used": sum(int(r["used"]) for r in costs if r["method"] == m),
                    "max": max(int(r["chars"]) for r in costs if r["method"] == m),
                }
                for m in ("Pair", "reverse")
            ],
        )
        return
    paths = list(csv_rows(out / "paths.csv"))
    counters = Counter()
    for row in paths:
        counters["queries"] += 1
        counters["offered"] += int(row["offers"]) > 0
        counters["implicit_offers"] += row["explicit"] == "0" and int(row["offers"]) > 0
        for k, v in row.items():
            if k == "name":
                continue
            if k.endswith("_chars"):
                counters[k] = max(counters[k], int(v))
            else:
                counters[k] += int(v)
    save(out / "usage.csv", [dict(counters)])


def run(s, notes, previous, out):
    combo = out.name == "combo"
    arms = ("linked", "source", "joint", "Flat", "reverse", "Pair") if combo else ARMS
    verify(notes, out.parent if combo else out, "inventory.csv", "measure-paths")
    verify(notes, out, "seal.csv", "measure-paths/combo" if combo else "measure-paths")
    base = s / "event-spans-v1"
    packets = s / "selective-open-v1/trial"
    assert (
        sha(previous / "evidence.csv")
        == "b7f194ed22c100b5fdfb0461e1cd1005e2a4b838e87e0b7a3ce39f377c4daf17"
    )

    def old(path):
        return {r["name"]: r for r in csv_rows(path) if r["method"] == "linked"}

    seq = {}

    def observe(name, m, view, groups, ref):
        seq[name, m] = (chronology(groups, ref, view)[0], len(ref))

    content = Bound(s, base, packets, out)
    measure_packets(
        s,
        base,
        packets,
        out,
        content,
        rotated_references(s),
        arms,
        old(notes / "event-budget/ordering.csv"),
        old(previous / "evidence.csv"),
        "linked",
        ("linked",),
        (),
        inspect=observe,
        unpack_page=unpack,
    )
    summarize(out, content.details, seq, arms)
    totals(out, content, arms)
    for file, keys in (
        ("numeric.csv", ["version"]),
        ("suite.csv", ["version", "category"]),
        ("ordering-summary.csv", []),
    ):
        prior = {
            (r["method"], *(r[k] for k in keys)): r
            for r in csv_rows(notes / "missing-fields/source" / file)
        }
        for r in csv_rows(out / file):
            if r["method"] in ("linked", "source"):
                r["method"] = "linked" if r["method"] == "linked" else "Pair"
                assert prior[r["method"], *(r[k] for k in keys)] == r


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
