"""Open packet locks and compare the entire evidence allowance."""

import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment import greedy
from joint_assignment_citations import measure
from measure import save, sha
from reader import load
from repeated_pack import MODES, MORE
from repeated_score import support
from repeated_search import STUDY
from role_match_score import records, rotated_references
from selective_open import STUDY as PREVIOUS
from selective_open import render
from selective_open_graph import unpack_packet
from selective_open_score import paired
from selective_open_witness import controls
from timeline_axes import STUDY as AXES
from timeline_axes import keywords

ARMS = ("uncertain", *MODES)


def opportunities(groups, ref, other, material, draft, bits):
    cited = {k for g in groups for opt in g for k in opt}
    lookup = {k: [keywords(x[2]) for x in material[k]] for k in cited & material.keys()}
    n = len(ref)
    result = {
        "targets": n,
        "best": measure(groups, ref, lookup, False)[1],
        "strict": measure(groups, ref, lookup, True)[1],
        "rotated": measure(groups, other, lookup, False)[1],
        "other": len(other),
        "visible": 0,
        "eligible": 0,
        "matched": 0,
    }
    if n == len(groups):
        matches = greedy(
            [[j for j in range(n) if bits[i * n + j] == "1"] for i in range(len(draft))]
        )
        result["matched"] = len(matches)
        for i, j in matches.items():
            for field in ("visible", "eligible"):
                result[field] += support(
                    keywords(ref[j]),
                    keywords(draft[i]),
                    groups[j],
                    material,
                    field == "eligible",
                )
    return result


def score(s, notes, base, axes, packets, out, content=None):
    verify(notes, packets, "seal.csv", PREVIOUS)
    verify(notes, out, "packet-seal.csv", STUDY)
    arms = ARMS
    if content:
        verify(notes, out / "alternative", "packet-seal.csv", STUDY + "/alternative")
        arms = (*ARMS, *MORE)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    _, matrices = controls(notes, packets)
    rotated = rotated_references(s)
    expected = {
        (r["name"], int(r["width"])): r
        for r in csv_rows(notes / PREVIOUS / "ordering.csv")
        if r["method"] == "uncertain"
    }
    prior = {
        (r["name"], int(r["width"])): r
        for r in csv_rows(notes / PREVIOUS / "coverage.csv")
    }
    rows = []
    coverage = []
    last = None
    for name, cat, n, status, refs, bank, p, groups, ref in records(s, base, packets):
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            layouts = load(out / "layouts" / (scope + ".json"))
            if content:
                extra = load(out / "alternative/layouts" / (scope + ".json"))
                for k, v in layouts.items():
                    v.update(extra[k])
            last = scope
        plans = layouts.pop(f"{name}_{n}")
        old = prior.pop((name, n))
        for m in arms:
            if m == "uncertain":
                cost, material = unpack_packet(bank, p, m)
            else:
                cost, material = render(bank, plans[m], set())
            assert cost <= 16000 and set(material) <= p["ptr"].keys()
            if m in ("mixed", *MORE):
                assert set(material) == p["ptr"].keys()
            full = {
                k
                for k in material.keys() & refs
                if any(
                    (x[0], x[1]) in {(r[0], r[1]) for r in bank[k]} for x in material[k]
                )
            }
            seen = len(refs & material.keys())
            if m == "uncertain":
                assert (
                    int(old["uncertain"]) == len(full) and int(old["present"]) == seen
                )
            row = {"name": name, "width": n, "method": m}
            coverage.append(
                {
                    **row,
                    "category": cat,
                    "status": status,
                    "refs": len(refs),
                    "present": seen,
                    "whole": len(full),
                    "complete": int(seen == len(refs)),
                    "intact": int(len(full) == len(refs)),
                }
            )
            if content:
                content.observe(row, cat, status, refs, ref, bank, material)
            if groups is None:
                continue
            stats = opportunities(
                groups,
                ref,
                rotated[name],
                material,
                cases[name]["lines"],
                matrices[name],
            )
            if m == "uncertain":
                prev = expected.pop((name, n))
                assert all(
                    int(prev[k]) == stats[k]
                    for k in ("best", "strict", "rotated", "targets")
                )
            rows.append({**row, **stats})
    assert (
        not expected
        and not prior
        and len(rows) == 400 * len(arms)
        and len(coverage) == 4000 * len(arms)
    )
    if content:
        content.finish(out)
        out = out / "alternative"
    save(out / "packet-ordering.csv", rows)
    save(out / "packet-coverage.csv", coverage)
    sums = []
    changes = []
    for width in (192, 384):
        group = [r for r in rows if r["width"] == width]
        valid = [r for r in coverage if r["width"] == width and r["status"] == "valid"]
        for m in arms:
            r = [x for x in group if x["method"] == m]
            v = [x for x in valid if x["method"] == m]
            assert (
                len(v) == 1444 and len(r) == 200 and sum(x["matched"] for x in r) == 310
            )
            sums.append(
                {
                    "width": width,
                    "method": m,
                    **{
                        k: sum(x[k] for x in r)
                        for k in ("best", "strict", "rotated", "visible", "eligible")
                    },
                    **{
                        k: sum(x[k] for x in v)
                        for k in ("present", "whole", "complete", "intact")
                    },
                }
            )
            if m != "uncertain":
                for key in (
                    "best",
                    "strict",
                    "rotated",
                    "visible",
                    "eligible",
                    "present",
                    "whole",
                ):
                    metric = key in ("present", "whole")
                    den = (
                        "refs"
                        if metric
                        else "other"
                        if key == "rotated"
                        else "matched"
                        if key in ("visible", "eligible")
                        else "targets"
                    )
                    changes.append(
                        {
                            "width": width,
                            **paired(
                                valid if metric else group, "uncertain", m, key, den
                            ),
                        }
                    )
    save(out / "packet-summary.csv", sums)
    save(out / "packet-paired.csv", changes)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
