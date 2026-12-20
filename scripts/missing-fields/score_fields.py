"""Only sealed packet addresses enter this stage. Digit strings are a proxy."""

import sys
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from fields import ARMS, NUMBER, study
from identity_slots_dates import verify
from intact_score import paired
from inventory_score import measure_packets
from measure import save, sha
from prewrite_score import unpack
from reader import load
from repeated_content import Content
from role_match_score import rotated_references
from sequence_score import chronology


def digits(text):
    return set(NUMBER.findall(text))


def values(material, keys):
    return set().union(*(digits(r[2]) for k in keys for r in material[k]))


def target(ref, question, available):
    return (digits(" ".join(ref)) - digits(question)) & available


class Numbers(Content):
    def __init__(self, s, base, packets):
        super().__init__(s, base, packets)
        self.s = s
        self.base = base
        self.details = []
        self.scope = None

    def observe(self, row, cat, status, refs, ref, bank, material):
        super().observe(row, cat, status, refs, ref, bank, material)
        if status != "valid":
            return
        name = row["name"]
        scope, index = name.rsplit("-", 1)
        if self.scope != scope:
            self.blind = load(self.s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            self.edits = load(self.base / "corrected" / scope / "rubrics.json")
            self.scope = scope
        q = self.blind[int(index) - 1]["question"]
        (alt,) = [r["rubric"] for r in self.edits[cat] if r["question"] == q]
        available = values(bank, refs)
        present = values(material, refs & material.keys())
        all_seen = values(material, material.keys())
        for version, rubric in [("original", ref), ("corrected", alt)]:
            expected = target(rubric, q, available)
            if expected:
                unrelated = all_seen - digits(q) - digits(" ".join(rubric))
                self.details.append(
                    {
                        "name": name,
                        "category": cat,
                        "version": version,
                        "method": row["method"],
                        "targets": len(expected),
                        "matched": len(expected & present),
                        "other": len(unrelated),
                    }
                )


def summarize(out, details, seq, arms=ARMS):
    scores = {}
    summary = []
    comparisons = []
    for version in ("original", "corrected"):
        for m in arms:
            subset = [
                r for r in details if r["method"] == m and r["version"] == version
            ]
            vals = {r["name"]: r["matched"] / r["targets"] for r in subset}
            assert len(vals) == len(subset)
            scores[version, m] = vals
            summary.append(
                {
                    "version": version,
                    "method": m,
                    "cases": len(vals),
                    "all_found": sum(v == 1 for v in vals.values()),
                    "matched": sum(r["matched"] for r in subset),
                    "targets": sum(r["targets"] for r in subset),
                    "mean": mean(vals.values()),
                    "other": sum(r["other"] for r in subset),
                }
            )
        for m in arms[:-1]:
            before, after = scores[version, m], scores[version, "Pair"]
            assert before.keys() == after.keys()
            comparisons.append(
                {
                    "version": version,
                    "control": m,
                    **paired({k: (v, after[k]) for k, v in before.items()}),
                }
            )
    save(out / "numeric.csv", summary)
    save(out / "paired.csv", comparisons)
    save(out / "details.csv", details)
    order = []
    for r in csv_rows(out / "order-total.csv"):
        m = r["method"]
        current = [count for (name, method), count in seq.items() if method == m]
        assert len(current) == 200
        order.append(
            {
                **r,
                "chronological": sum(i for i, n in current),
                "complete_chronological": sum(i == n for i, n in current),
                "complete_strict": sum(
                    r["strict"] == r["targets"]
                    for r in csv_rows(out / "ordering.csv")
                    if r["method"] == m
                ),
            }
        )
    save(out / "ordering-summary.csv", order)


def score(s, notes, previous, out):
    verify(notes, out, "seal.csv", study(out))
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

    content = Numbers(s, base, packets)
    measure_packets(
        s,
        base,
        packets,
        out,
        content,
        rotated_references(s),
        ARMS,
        old(notes / "event-budget/ordering.csv"),
        old(previous / "evidence.csv"),
        "linked",
        ("linked",),
        (),
        inspect=observe,
        unpack_page=unpack,
    )
    summarize(out, content.details, seq)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
