"""Join the original trace only after freezing this run."""

import sys
from pathlib import Path

from clauses import csv_rows
from group_compare import keyed
from measure import save, sha
from participant_score import evaluate


def score(b, gn, base, pt, lab):
    out = lab / "output"
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    evidence = lab / "participants/output"
    revisions = keyed(out / "revisions.csv", "uid")
    evaluate(b, gn, base, out, evidence=evidence, added_plans=[u for (u,) in revisions])
    claims = keyed(out / "decisions.csv", "method", "arm", "name")
    trace = csv_rows(pt / "trace.csv")
    assert len(trace) == 7
    rows = []
    for r in trace:
        uid = r["uid"]
        x = revisions.get((uid,), {})
        row = {
            "uid": uid,
            "stored": int(bool(x)),
            "target": x.get("target", ""),
            "previous": x.get("previous", ""),
        }
        for method in ("baseline", "linked", "reported"):
            row[method] = sum(
                y["id" + side] == uid
                for (m, arm, _), y in claims.items()
                if m == method and arm == "prior"
                for side in "AB"
            )
        rows.append(row)
    save(out / "recovery.csv", rows)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
