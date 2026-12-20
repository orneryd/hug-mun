"""Post-seal rubric diagnostics. The packer has no access to this evaluator."""

import sys
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from inventory_score import measure_packets
from line_evidence_audit import words
from measure import save, sha
from prewrite_score import unpack
from repeated_content import Content
from reserve import ARMS
from role_match_score import rotated_references
from timeline_axes import keywords


def ordered(options):
    # Process eligible turns backwards within each target to prevent reusing
    # that target. Strict increase disallows reuse of a source turn.
    ends = []
    for choices in options:
        for x in sorted(choices, reverse=True):
            i = bisect_left(ends, x)
            if i == len(ends):
                ends.append(x)
            else:
                ends[i] = x
    return len(ends)


def chronology(groups, ref, view):
    keys = {opt[0] for g in groups for opt in g if len(opt) == 1}
    evidence = {
        int(k[1:]): [keywords(x[2]) for x in view[k]] for k in keys & view.keys()
    }
    choices = []
    for item in ref:
        terms = words(item)
        threshold = max(2, (len(terms) + 1) // 2)
        choices.append(
            {
                k
                for k, parts in evidence.items()
                if any(len(p & terms) >= threshold for p in parts)
            }
        )
    return ordered(choices), sum(map(bool, choices))


def score(s, notes, out, pub):
    verify(pub.parent, out, "seal.csv", pub.name)
    base = s / "event-spans-v1"
    packets = s / "selective-open-v1/trial"

    def old(file):
        path = s / "intact-v1" / file
        if file == "evidence.csv":
            assert (
                sha(path)
                == "646a1a356ff710a70ea1145435e3bf0c4113d5d7ff5fd0650b10ac5bea4d14f7"
            )
        else:
            assert sha(path) == sha(notes / "temporal-intact" / file)
        return {r["name"]: r for r in csv_rows(path) if r["method"] == ARMS[0]}

    seq = []

    def observe(name, m, view, groups, ref):
        num, possible = chronology(groups, ref, view)
        seq.append(
            {
                "name": name,
                "method": m,
                "ordered": num,
                "possible": possible,
                "events": len(ref),
            }
        )

    measure_packets(
        s,
        base,
        packets,
        out,
        Content(s, base, packets),
        rotated_references(s),
        ARMS,
        old("ordering.csv"),
        old("evidence.csv"),
        ARMS[0],
        (ARMS[0],),
        (("Flat", "Joint"), ("focusFlat", "focusJoint"), ("Recent", "Joint")),
        inspect=observe,
        unpack_page=unpack,
    )
    save(out / "sequence.csv", seq)
    summarize(out)


def summarize(out):
    seq = {(r["name"], r["method"]): r for r in csv_rows(out / "sequence.csv")}
    cases = defaultdict(dict)
    routed = {r["name"] for r in csv_rows(out / "paths.csv")}
    for r in csv_rows(out / "ordering.csv"):
        name, m = r["name"], r["method"]
        x = seq[name, m]
        cases[m][name] = {
            k: int(v) for k, v in {**r, **x}.items() if k not in ("name", "method")
        }
    assert len(seq) == 200 * len(ARMS)
    summary = []
    changes = []
    for m in ARMS:
        rows = cases[m]
        assert len(rows) == 200
        for group in ["all", "100K", "500K", "1M", "10M"]:
            subset = [
                r
                for n, r in rows.items()
                if group == "all" or n.startswith(group + "-")
            ]
            summary.append(
                dict(
                    method=m,
                    length=group,
                    n=len(subset),
                    routed=sum(
                        n in routed
                        for n in rows
                        if group == "all" or n.startswith(group + "-")
                    ),
                    **{
                        k: sum(r[k] for r in subset)
                        for k in ("events", "strict", "rotated", "ordered", "possible")
                    },
                    strict_all=sum(r["strict"] == r["events"] for r in subset),
                    ordered_all=sum(r["ordered"] == r["events"] for r in subset),
                    mean_strict=mean(r["strict"] / r["events"] for r in subset),
                    mean_ordered=mean(r["ordered"] / r["events"] for r in subset),
                )
            )
        for control in (ARMS[0], "Flat", "focusFlat"):
            if control == m:
                continue
            for metric in ("strict", "ordered"):
                scores = {
                    name: (
                        cases[control][name][metric] / r["events"],
                        r[metric] / r["events"],
                    )
                    for name, r in rows.items()
                }
                changes.append(
                    dict(control=control, method=m, metric=metric, **paired(scores))
                )
    save(out / "summary.csv", summary)
    save(out / "differences.csv", changes)
    paths = list(csv_rows(out / "paths.csv"))
    save(
        out / "traversal.csv",
        [
            dict(
                questions=len(paths),
                **{k: sum(int(r[k]) for r in paths) for k in paths[0] if k != "name"},
            )
        ],
    )
    costs = list(csv_rows(out / "costs.csv"))
    detail = []
    for m in ARMS:
        rows = [r for r in costs if r["method"] == m]
        assert len(rows) == len(paths)
        detail.append(
            dict(
                method=m,
                max_chars=max(int(r["chars"]) for r in rows),
                **{
                    k: mean(int(r[k]) for r in rows)
                    for k in ("chars", "reports", "added", "lost")
                },
            )
        )
    save(out / "allocation.csv", detail)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
