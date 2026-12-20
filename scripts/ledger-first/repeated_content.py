"""Exploratory audit. Reference terms never enter a retrieval function."""

import re
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from statistics import mean

from measure import save
from reader import load
from repeated_layout_score import ARMS, score
from repeated_pack import MORE
from role_match_score import records
from selective_open_score import paired
from span_read import bag

PREFIX = re.compile(
    r"^\s*(?:the\s+)?LLM response should (?:state|contain)\s*:\s*", re.IGNORECASE
)


def reference(rubric):
    assert isinstance(rubric, list) and all(isinstance(x, str) for x in rubric)
    return bag(" ".join(PREFIX.sub("", x) for x in rubric))


def words(material, refs):
    return set().union(
        *(bag(row[2]) for k in refs & material.keys() for row in material[k])
    )


class Content:
    def __init__(self, s, base, packets):
        self.rows = []
        self.targets = {}
        self.other = {}
        ids = defaultdict(list)
        last = None
        for name, cat, n, _, _, _, _, _, ref in records(s, base, packets):
            if n != 192:
                continue
            scope, idx = name.rsplit("-", 1)
            if scope != last:
                corrected = load(base / "corrected" / scope / "rubrics.json")
                blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
                last = scope
            question = blind[int(idx) - 1]["question"]
            alt = [r["rubric"] for r in corrected[cat] if r["question"] == question]
            assert len(alt) == 1
            self.targets[name] = (
                cat,
                bag(question),
                reference(ref),
                reference(alt[0]),
                int(ref != alt[0]),
            )
            ids[scope.split("-")[0], cat, int(idx)].append(name)
        for group in ids.values():
            assert len(group) > 1
            for a, b in pairwise(sorted(group) + [min(group)]):
                assert a.rsplit("-", 1)[0] != b.rsplit("-", 1)[0]
                self.other[a] = b
        assert (
            len(self.other) == 2000 and sum(r[-1] for r in self.targets.values()) == 3
        )

    def observe(self, row, cat, status, refs, ref, bank, material):
        name = row["name"]
        kind, q, raw, alt, edit = self.targets[name]
        assert cat == kind and reference(ref) == raw
        if status != "valid":
            assert not refs
        present = words(material, refs)
        graph = words(bank, refs)
        result = {**row, "category": cat, "status": status, "edit": edit}
        for metric, terms in zip(
            ("original", "corrected", "rotated", "alt_rotated"),
            (raw, alt, *self.targets[self.other[name]][2:4]),
            strict=True,
        ):
            target = (terms - q) & graph
            result[metric + "_available"] = len(target)
            result[metric] = len(target & present)
        self.rows.append(result)

    def finish(self, out):
        assert len(self.rows) == 20000
        save(out / "details.csv", self.rows)
        differences = []
        for n in (192, 384):
            for pos, neg in (("original", "rotated"), ("corrected", "alt_rotated")):
                shared = []
                for r in self.rows:
                    if (
                        r["width"] == n
                        and r[pos + "_available"]
                        and r[neg + "_available"]
                    ):
                        a = r[pos] / r[pos + "_available"]
                        b = r[neg] / r[neg + "_available"]
                        shared.append(
                            {
                                "name": r["name"],
                                "method": r["method"],
                                "target": a,
                                "control": b,
                                "difference": a - b,
                                "unit": 1,
                            }
                        )
                for m in (*ARMS[1:], *MORE):
                    for k in ("target", "control", "difference"):
                        differences.append(
                            {
                                "width": n,
                                "version": pos,
                                **paired(shared, "uncertain", m, k, "unit"),
                            }
                        )
        save(out / "matched-content.csv", differences)
        totals = []
        changes = []
        for n in (192, 384):
            group = [r for r in self.rows if r["width"] == n and r["status"] == "valid"]
            for cat in ["all", *sorted({r["category"] for r in self.rows})]:
                part = [r for r in group if cat in ("all", r["category"])]
                for metric in ("original", "corrected", "rotated", "alt_rotated"):
                    den = metric + "_available"
                    for m in (*ARMS, *MORE):
                        valid = [x for x in part if x["method"] == m]
                        rows = [x for x in valid if x[den]]
                        totals.append(
                            {
                                "width": n,
                                "category": cat,
                                "metric": metric,
                                "method": m,
                                "valid": len(valid),
                                "recoverable": len(rows),
                                "available": sum(x[den] for x in rows),
                                "hits": sum(x[metric] for x in rows),
                                "all": sum(x[metric] == x[den] for x in rows),
                                "mean_pct": round(
                                    100 * mean(x[metric] / x[den] for x in rows), 4
                                )
                                if rows
                                else "",
                            }
                        )
                        if cat == "all" and m != "uncertain":
                            changes.append(
                                {
                                    "width": n,
                                    **paired(part, "uncertain", m, metric, den),
                                }
                            )
        save(out / "content.csv", totals)
        save(out / "content-paired.csv", changes)


if __name__ == "__main__":
    args = list(map(Path, sys.argv[1:]))
    score(*args, Content(args[0], args[2], args[4]))
