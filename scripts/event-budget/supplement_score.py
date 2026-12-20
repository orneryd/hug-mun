"""Exploratory post-lock comparison with unranked inputs appended."""

import sys
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from joint_assignment_citations import measure
from measure import save, sha
from prewrite import encode
from reader import load
from role_match_score import records
from sequence_score import chronology
from timeline_axes import keywords


def score(s, pub, out):
    verify(pub.parent, out, "seal.csv", pub.name)
    assert (
        sha(out / "supplement.json") == (pub / "supplement.sha256").read_text().strip()
    )
    added = load(out / "supplement.json")
    results = []
    last = None
    for name, category, n, status, refs, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or name not in added:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            last = scope
            methods = load(out / "pack" / (scope + ".json"))
        missing, after = added.pop(name)
        before = methods[name]["Joint"]
        _, old = encode(bank, before)
        body, new = encode(bank, after)
        assert not (old.keys() & set(missing))
        if not missing:
            assert before == after
        row = {
            "name": name,
            "omitted": len(missing),
            "restored": len(new.keys() & set(missing)),
            "cited_omitted": len(refs & set(missing)),
            "cited_restored": len(refs & set(missing) & new.keys()),
            "lost": len(old.keys() - new.keys()),
            "cited_lost": len((refs & old.keys()) - new.keys()),
            "valid": int(status == "valid"),
            "prior_complete": int(status == "valid" and refs <= old.keys()),
            "after_complete": int(status == "valid" and refs <= new.keys()),
            "chars": len(body),
        }
        if groups is not None:
            keys = {k for g in groups for opt in g for k in opt}
            for prefix, v in [("prior", old), ("after", new)]:
                lookup = {k: [keywords(x[2]) for x in v[k]] for k in keys & v.keys()}
                row[prefix + "_strict"] = measure(groups, ref, lookup, True)[1]
                row[prefix + "_ordered"] = chronology(groups, ref, v)[0]
            row["events"] = len(ref)
        else:
            row.update(
                prior_strict=0,
                prior_ordered=0,
                after_strict=0,
                after_ordered=0,
                events=0,
            )
        results.append(row)
    assert not added and len(results) == 221
    save(out / "pool-audit.csv", results)
    save(
        out / "pool-totals.csv",
        [
            {
                "questions": len(rows),
                "group": key,
                **{
                    field: sum(r[field] for r in rows)
                    for field in results[0]
                    if field not in ("name", "chars")
                },
                "mean_chars": mean(r["chars"] for r in rows),
            }
            for key, rows in [
                ("routed", results),
                ("ordering", [r for r in results if r["events"]]),
            ]
        ],
    )


def coverage(out):
    results = []
    for metric in ("present", "full"):
        values = {}
        for row in csv_rows(out / "evidence.csv"):
            if row["status"] == "valid":
                values.setdefault(row["method"], {})[row["name"]] = int(
                    row[metric] == row["refs"]
                )
        for name, scores in values.items():
            control = values["both_pages"]
            assert scores.keys() == control.keys() and len(scores) == 1444
            results.append(
                {
                    "method": name,
                    "metric": metric,
                    "complete": sum(scores.values()),
                    **paired({k: (control[k], v) for k, v in scores.items()}),
                }
            )
    save(out / "coverage.csv", results)


if __name__ == "__main__":
    s, pub, out = map(Path, sys.argv[1:])
    score(s, pub, out)
    coverage(out)
