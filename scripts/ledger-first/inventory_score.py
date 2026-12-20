"""Post-lock measurement for question-first source inventories."""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from identity_slots_dates import verify
from inventory_more import MORE, NEW
from joint_assignment_citations import measure
from layout_audit import compare
from measure import save
from reader import load
from repeated_content import Content
from repeated_search import STUDY as PRIOR
from role_match_score import records, rotated_references
from selective_open import render
from source_inventory import ARMS, STUDY, check
from timeline_axes import keywords


def evaluate(s, notes, base, packets, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, out, "more-lock.csv", STUDY)
    verify(notes, out, "peak-lock.csv", STUDY)
    methods = ARMS + MORE + NEW
    content = Content(s, base, packets)
    rotated = rotated_references(s)
    expected = {
        r["name"]: r
        for r in csv_rows(notes / PRIOR / "alternative/packet-ordering.csv")
        if r["width"] == "192" and r["method"] == "value"
    }
    old_content = {
        r["name"]: r
        for r in csv_rows(notes / PRIOR / "details.csv")
        if r["width"] == "192" and r["method"] == "value"
    }

    measure_packets(
        s,
        base,
        packets,
        out,
        content,
        rotated,
        methods,
        expected,
        old_content,
        "draft",
        ("draft", "hybrid", "chain", *NEW),
        (
            ("question", "hybrid"),
            ("hybrid", "chain"),
            ("chain", "combined"),
            ("combined", "chain_multi"),
            ("combined", "expanded"),
            ("expanded", "peak"),
        ),
        ("more", "peak"),
    )


def measure_packets(
    s,
    base,
    packets,
    out,
    content,
    rotated,
    methods,
    expected,
    old_content,
    control_method,
    caps,
    comparisons,
    extras=(),
    inspect=None,
    unpack_page=None,
):
    last = None
    pages = {}
    ordering = []
    ceilings = []
    with (out / ("pages.jsonl" if unpack_page is None else "decoded.jsonl")).open(
        "w"
    ) as checks:
        for name, cat, width, status, refs, bank, _, groups, ref in records(
            s, base, packets
        ):
            if width != 192:
                continue
            scope = name.rsplit("-", 1)[0]
            if scope != last:
                if last is not None:
                    assert not pages
                pages = load(out / "pack" / (scope + ".json"))
                extra = [load(out / folder / (scope + ".json")) for folder in extras]
                last = scope
            variants = pages.pop(name)
            for arm in extra:
                variants.update(arm.pop(name))
            assert set(variants) == set(methods)
            for m in methods:
                rows = variants[m]
                if unpack_page is None:
                    cost, addresses = check(bank, rows)
                    _, view = render(bank, rows, set())
                else:
                    cost, addresses, view = unpack_page(bank, rows)
                print(json.dumps([cost, addresses], separators=(",", ":")), file=checks)
                complete = {
                    k
                    for k in view.keys() & refs
                    if any(
                        (a, b) in {(x[0], x[1]) for x in bank[k]} for a, b, _ in view[k]
                    )
                }
                row = {
                    "name": name,
                    "method": m,
                    "present": len(refs & view.keys()),
                    "refs": len(refs),
                    "full": len(complete),
                }
                content.observe(row, cat, status, refs, ref, bank, view)
                if m == control_method:
                    old = old_content.pop(name)
                    assert all(
                        str(v) == old[k]
                        for k, v in content.rows[-1].items()
                        if k in old and k != "method"
                    )
                if groups is None:
                    continue
                cited = {k for group in groups for option in group for k in option}
                lookup = {
                    k: [keywords(x[2]) for x in view[k]] for k in cited & view.keys()
                }
                if inspect is not None:
                    inspect(name, m, view, groups, ref)
                if m in caps:
                    unlimited = {
                        k: [keywords(x[2]) for x in bank[k]]
                        for k in cited & view.keys()
                    }
                    ceilings.append(
                        {
                            "name": name,
                            "method": m,
                            "strict": measure(groups, ref, unlimited, True)[1],
                            "best": measure(groups, ref, unlimited, False)[1],
                            "targets": len(ref),
                        }
                    )
                matched = measure(groups, ref, lookup, False)[1]
                strict = measure(groups, ref, lookup, True)[1]
                control = measure(groups, rotated[name], lookup, False)[1]
                result = {
                    "name": name,
                    "method": m,
                    "targets": len(ref),
                    "best": matched,
                    "strict": strict,
                    "rotated": control,
                }
                if m == control_method:
                    prev = expected.pop(name)
                    assert all(
                        str(v) == prev[k] for k, v in result.items() if k != "method"
                    )
                ordering.append(result)
    assert (
        not pages
        and not expected
        and not old_content
        and len(content.rows) == 2000 * len(methods)
        and len(ordering) == 200 * len(methods)
    )
    save(out / "ceilings.csv", ceilings)
    save(out / "ordering.csv", ordering)
    save(out / "evidence.csv", content.rows)
    totals = []
    changes = []
    for m in methods:
        results = [r for r in ordering if r["method"] == m]
        for k in ("strict", "best"):
            before = {
                r["name"]: r[k] / r["targets"]
                for r in ordering
                if r["method"] == control_method
            }
            changes.append(
                {
                    "method": m,
                    "metric": k,
                    **compare(
                        {
                            r["name"]: (before[r["name"]], r[k] / r["targets"])
                            for r in results
                        }
                    ),
                }
            )
        totals.append(
            {
                "method": m,
                **{
                    k: sum(r[k] for r in results)
                    for k in ("targets", "strict", "best", "rotated")
                },
            }
        )
    for b, m in comparisons:
        before = {
            r["name"]: r["strict"] / r["targets"] for r in ordering if r["method"] == b
        }
        changes.append(
            {
                "method": b + " to " + m,
                "metric": "strict",
                **compare(
                    {
                        r["name"]: (before[r["name"]], r["strict"] / r["targets"])
                        for r in ordering
                        if r["method"] == m
                    }
                ),
            }
        )
    save(out / "order-total.csv", totals)
    save(out / "changes.csv", changes)
    groups = defaultdict(list)
    for r in content.rows:
        for kind in (r["category"], "combined"):
            groups[kind, r["method"]].append(r)
    summaries = []
    for (category, m), rows in sorted(groups.items()):
        usable = [r for r in rows if r["status"] == "valid"]
        for positive, other in (("original", "rotated"), ("corrected", "alt_rotated")):
            ok = [r for r in usable if r[positive + "_available"]]
            paired = [r for r in ok if r[other + "_available"]]

            def fraction(data, k):
                return mean(r[k] / r[k + "_available"] for r in data) if data else ""

            summaries.append(
                {
                    "category": category,
                    "method": m,
                    "version": positive,
                    "all": len(rows),
                    "valid": len(usable),
                    "complete": sum(r["present"] == r["refs"] for r in usable),
                    "whole": sum(r["full"] == r["refs"] for r in usable),
                    "terms": len(ok),
                    "recovered": fraction(ok, positive),
                    "paired": len(paired),
                    "target": fraction(paired, positive),
                    "control": fraction(paired, other),
                }
            )
    save(out / "suite.csv", summaries)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
