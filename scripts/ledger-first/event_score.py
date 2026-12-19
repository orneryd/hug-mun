"""Post-freeze evaluation only. No annotations are supplied to the graph."""

import sys
from collections import Counter
from pathlib import Path

from answer_score import score
from attach_score import compatible, reference
from clauses import csv_rows
from group_compare import keyed
from measure import save
from reader import load
from resolve_audit import labels
from speech_calendar import audit


def run(b, gn, base, qi, out):
    score(b, gn, base, out)
    audit(b, base, out)
    before = keyed(qi / "exploratory/decisions.csv", "method", "arm", "name")
    records = {r["uid"]: r for r in load(base / "records.json")}
    refs = {name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups}
    links = keyed(out / "links.csv", "uid")
    cohort = {(r["name"], r["side"]) for r in csv_rows(qi / "exploratory/recovery.csv")}
    assert len(cohort) == 13
    rows = []
    for r in csv_rows(out / "decisions.csv"):
        name = r["name"]
        old = before["qualified", r["arm"], name]
        for j, s in enumerate("AB"):
            for col in ("lead", "role"):
                assert r[col + s] == old[col + s]
            uid = r["id" + s]
            if uid != "0":
                k = int(links[uid,]["role"])
                req = int(r["role" + s])
                assert k == req or (req == 1 and k == 2)
            if uid == old["id" + s] and old["stage" + s] != "ambiguous":
                continue
            x = records[int(r["lead" + s])]
            mapped = name in refs
            same_day = same_source = ""
            if mapped:
                groups, targets = refs[name]
                same_day = int(
                    compatible([x[k] for k in ("year", "month", "day")], targets[j])
                )
                same_source = int(x["turn"] in groups[j])
            rows.append(
                {
                    "name": name,
                    "side": s,
                    "method": r["method"],
                    "arm": r["arm"],
                    "target13": int((name, s) in cohort),
                    "before": old["id" + s],
                    "after": uid,
                    "role": r["role" + s],
                    "stage": r["stage" + s],
                    "lead_source": same_source,
                    "lead_day": same_day,
                }
            )
    save(out / "comparisons.csv", rows)
    truth = keyed(gn / "routes-key.csv", "id")
    audit_rows = []
    for arm in ("arrival", "final"):
        checks = [r for r in csv_rows(out / "origins.csv") if r["arm"] == arm]
        assert len(checks) == 20
        c = Counter()
        for r in checks:
            expected = truth[r["report"],]["origin"]
            if r["root"] == expected:
                c["separate" if r["report"] == expected else "relay"] += 1
            else:
                c["missed" if r["report"] == r["root"] else "wrong_link"] += 1
            c["conflict"] += int(r["conflict"])
        audit_rows.append(
            {
                "arm": arm,
                "reports": len(checks),
                "roots": len({r["root"] for r in checks}),
                **{
                    k: c[k]
                    for k in ("separate", "relay", "missed", "wrong_link", "conflict")
                },
            }
        )
    save(out / "provenance.csv", audit_rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
