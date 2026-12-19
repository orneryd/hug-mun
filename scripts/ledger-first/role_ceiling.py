"""Post-score diagnostic only. How many requested pairs are present in the frozen pools?"""

import sys
from collections import Counter
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from measure import save, sha
from reader import load
from resolve_audit import labels


def check(b, lab):
    out = lab / "output"
    for r in csv_rows(out / "manifest.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    plans = load(lab / "plans.json")
    records = {r["uid"]: r for r in load(lab / "records.json")}
    scores = {r["name"]: r for r in csv_rows(out / "pairs.csv")}
    detail = []
    for name, q, _, groups in labels(b):
        if not groups:
            continue
        counts = {"name": name, "references": int(all(reference(q)))}
        for stage in ("turn", "date", "raw", "guarded"):

            def eligible(i, g, target, stage=stage):
                r = records[i]
                if r["turn"] not in g:
                    return False
                if stage == "turn":
                    return True
                if not compatible([r["year"], r["month"], r["day"]], target):
                    return False
                return stage == "date" or bool(
                    r["prior" if stage == "raw" else "attached"]
                )

            left, right = (
                [uid for uid in ids if eligible(uid, g, target)]
                for ids, g, target in zip(
                    plans[name]["ids"], groups, reference(q), strict=True
                )
            )
            counts[stage + "_sides"] = int(bool(left)) + int(bool(right))
            counts[stage + "_pair"] = int(any(a != z for a in left for z in right))
        for arm in ("plain", "prior", "constrained"):
            assert int(scores[name][arm]) <= counts["date_pair"]
        detail.append(counts)
    assert len(detail) == 195
    total = Counter()
    for r in detail:
        total.update({k: v for k, v in r.items() if k != "name"})
    save(out / "availability.csv", detail)
    save(out / "ceiling.csv", [dict(total)])


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
