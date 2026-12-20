"""Join only intact adjacent pieces from the same visible source, then audit."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save
from reader import load
from reserve import ARMS
from role_match_score import records, rotated_references
from timeline_axes import keywords


def join(bank, rows):
    parts = defaultdict(list)
    pairs = defaultdict(list)
    last = None
    for k, j, a, b in rows:
        raw = bank[k][j][2]
        piece = keywords(raw[a:b])
        parts[k].append(piece)
        if a == 0 and b == len(raw):
            if last and last[:2] == (k, j - 1):
                pairs[k].append(last[2] | piece)
            last = (k, j, piece)
        else:
            last = None
    return parts, {k: xs + pairs[k] for k, xs in parts.items()}


def run(s, pub, out):
    verify(pub.parent, out, "seal.csv", pub.name)
    rotated = rotated_references(s)
    strict = {
        (r["name"], r["method"]): int(r["strict"])
        for r in csv_rows(out / "ordering.csv")
    }
    last = None
    results = []
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if last != scope:
            last = scope
            pages = load(out / "pack" / (scope + ".json"))
        for m in ARMS:
            original, expanded = join(bank, pages[name][m])
            row = {
                "name": name,
                "method": m,
                "events": len(ref),
                "other_events": len(rotated[name]),
            }
            for label, terms in [("single", original), ("joined", expanded)]:
                row[label] = measure(groups, ref, terms, True)[1]
                row[label + "_other"] = measure(groups, rotated[name], terms, True)[1]
            assert row["single"] == strict.pop((name, m)) <= row["joined"]
            assert row["single_other"] <= row["joined_other"]
            results.append(row)
    assert not strict
    save(out / "visible-pairs.csv", results)
    totals = []
    for m in ARMS:
        rows = [r for r in results if r["method"] == m]
        for suffix, denom in [("", "events"), ("_other", "other_events")]:
            a, b = "single" + suffix, "joined" + suffix
            diff = paired({r["name"]: (r[a] / r[denom], r[b] / r[denom]) for r in rows})
            totals.append(
                dict(
                    method=m,
                    reference="rotated" if suffix else "own",
                    events=sum(r[denom] for r in rows),
                    before=sum(r[a] for r in rows),
                    after=sum(r[b] for r in rows),
                    **diff,
                )
            )
    save(out / "joined.csv", totals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
